# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import api, fields, models

BASIS_MONTHS = {'monthly': 1, 'yearly': 12}


class SaleOrderLine(models.Model):
    """The period price is the only price that is entered; ``price_unit`` is
    always derived from it and is never used as the source of a conversion:

        price_unit = period price * plan months / basis months
    """
    _inherit = 'sale.order.line'

    subscription_period_price = fields.Float(
        string='Period Price', min_display_digits='Product Price',
        help='Price for one month or one year, depending on the price period. '
             'The unit price is derived from it for the recurring plan.')
    subscription_price_basis = fields.Selection(
        [('monthly', 'Monthly'), ('yearly', 'Yearly')],
        string='Price Period',
        help='Period the period price refers to.')
    subscription_price_source = fields.Selection(
        [('catalog', 'Product or pricelist'),
         ('plan', 'Recurring plan price'),
         ('manual', 'Entered manually')],
        string='Price Source', readonly=False,
        help='Manually entered prices are never replaced by a recomputation, '
             'except when another pricelist is selected.')
    is_subscription_period_priced = fields.Boolean(
        compute='_compute_is_subscription_period_priced')

    @api.depends('product_id', 'display_type', 'order_id.plan_id')
    def _compute_is_subscription_period_priced(self):
        for line in self:
            line.is_subscription_period_priced = (
                line._is_subscription_line()
                and line.order_id._get_plan_period_months() != 0)

    # --- Helpers ---
    def _is_subscription_line(self):
        self.ensure_one()
        return bool(
            self.order_id
            and self.product_id.recurring_invoice
            and not self.display_type
            and not self.is_downpayment
            and not self.combo_item_id
            and self.product_type != 'combo')

    def _is_subscription_price_frozen(self):
        """Saved lines of confirmed orders keep their price."""
        self.ensure_one()
        return bool(self._origin.id) and (
            self.state not in ('draft', 'sent') or self.qty_invoiced > 0)

    @api.model
    def _get_period_price_factor(self, order, basis):
        """Multiplier from the period price to the unit price. Without a plan
        the price is kept as is. None when the plan is not supported."""
        basis_months = BASIS_MONTHS[basis or 'monthly']
        months = order._get_plan_period_months()
        if months is None:
            return 1.0
        return months / basis_months if months else None

    @api.model
    def _convert_period_price(self, price, order, basis):
        factor = self._get_period_price_factor(order, basis)
        if factor is None:
            return None
        if factor == 1.0:
            return price
        currency = order.currency_id or order.company_id.currency_id or self.env.company.currency_id
        return currency.round(price * factor)

    def _get_product_price_basis(self):
        self.ensure_one()
        return self.product_id.subscription_price_basis or 'monthly'

    def _with_period_price_sync(self):
        # sale_write_from_compute: keep technical_price_unit when written alone
        return self.with_context(
            subscription_period_sync=True, sale_write_from_compute=True)

    def _has_plan_price_rule(self):
        """Whether Odoo priced the line with a price specific to the plan."""
        self.ensure_one()
        rule = self.pricelist_item_id
        return bool('plan_id' in rule._fields and rule.plan_id)

    def _get_period_vals_from_unit_price(self, price_unit, order, basis, source):
        """Describe a given unit price without changing it."""
        factor = self._get_period_price_factor(order, basis)
        return {
            # Not rounded: converting back must give exactly price_unit.
            'subscription_period_price': price_unit / factor if factor else price_unit,
            'subscription_price_basis': basis,
            'subscription_price_source': source,
        }

    # --- Prices coming from Odoo ---
    def _compute_price_unit(self):
        """Do not let recomputations replace entered or confirmed prices."""
        kept = self.browse()
        if not self.env.context.get('subscription_replace_manual_price'):
            kept = self.filtered(lambda line: line._is_subscription_line() and (
                line.subscription_price_source == 'manual'
                or line._is_subscription_price_frozen()))
        return super(SaleOrderLine, self - kept)._compute_price_unit()

    def _reset_price_unit(self):
        self.ensure_one()
        if not self._is_subscription_line():
            return super()._reset_price_unit()
        line = self._with_period_price_sync()
        # The rule depends on the plan, which may just have been changed.
        line.invalidate_recordset(['pricelist_item_id'], flush=False)
        super(SaleOrderLine, line)._reset_price_unit()
        basis = line._get_product_price_basis()
        if line._has_plan_price_rule():
            # Already the price of a whole billing period.
            line.update(line._get_period_vals_from_unit_price(
                line.price_unit, line.order_id, basis, 'plan'))
            return None
        line.update({
            'subscription_period_price': line.price_unit,
            'subscription_price_basis': basis,
            'subscription_price_source': 'catalog',
        })
        line._apply_period_price()
        return None

    # --- Unit price derived from the period price ---
    def _apply_period_price(self):
        self.ensure_one()
        line = self._with_period_price_sync()
        price = line._convert_period_price(
            line.subscription_period_price, line.order_id, line.subscription_price_basis)
        if price is None:
            return
        vals = {'price_unit': price}
        if line.subscription_price_source != 'manual':
            vals['technical_price_unit'] = price
        line.update(vals)

    def _update_price_for_plan(self):
        for line in self:
            if (not line._is_subscription_line() or not line.subscription_price_source
                    or line._is_subscription_price_frozen()):
                continue
            if line.subscription_price_source != 'manual':
                line.invalidate_recordset(['pricelist_item_id'], flush=False)
                if line.subscription_price_source == 'plan' or line._has_plan_price_rule():
                    line._reset_price_unit()
                    continue
            line._apply_period_price()

    @api.onchange('subscription_period_price', 'subscription_price_basis')
    def _onchange_subscription_period_price(self):
        for line in self:
            if not line._is_subscription_line():
                continue
            price = line._convert_period_price(
                line.subscription_period_price, line.order_id, line.subscription_price_basis)
            if price is None:
                continue
            # Also called after the price was set from the product: only a
            # value that does not match the current price was entered by hand.
            if (line.currency_id.compare_amounts(price, line.price_unit)
                    or line.subscription_price_basis != line._get_product_price_basis()):
                line.subscription_price_source = 'manual'
                line._apply_period_price()

    # --- CRUD ---
    @api.model_create_multi
    def create(self, vals_list):
        explicit_price = []
        for vals in vals_list:
            if 'subscription_period_price' in vals and vals.get('order_id'):
                product = self.env['product.product'].browse(vals.get('product_id'))
                if product.recurring_invoice and not vals.get('display_type'):
                    basis = (vals.get('subscription_price_basis')
                             or product.subscription_price_basis or 'monthly')
                    price = self._convert_period_price(
                        vals['subscription_period_price'] or 0.0,
                        self.env['sale.order'].browse(vals['order_id']), basis)
                    vals['subscription_price_basis'] = basis
                    vals.setdefault('subscription_price_source', 'manual')
                    if price is not None:
                        vals['price_unit'] = price
            explicit_price.append('price_unit' in vals)
        lines = super().create(vals_list)
        for line, explicit in zip(lines, explicit_price):
            if not line.subscription_price_source and line._is_subscription_line():
                line._init_period_price(explicit)
        return lines

    def _init_period_price(self, explicit):
        """Fill the period price of a line created without one (website,
        renewals, other modules...). The unit price is left untouched."""
        self.ensure_one()
        vals = None
        if not explicit:
            virtual = self.new(origin=self)
            virtual._reset_price_unit()
            if not self.currency_id.compare_amounts(virtual.price_unit, self.price_unit):
                vals = {fname: virtual[fname] for fname in (
                    'subscription_period_price', 'subscription_price_basis',
                    'subscription_price_source')}
        if vals is None:
            vals = self._get_period_vals_from_unit_price(
                self.price_unit, self.order_id,
                self.subscription_price_basis or self._get_product_price_basis(), 'manual')
        self._with_period_price_sync().write(vals)

    def write(self, vals):
        period_fields = {'subscription_period_price', 'subscription_price_basis'}
        if (self.env.context.get('subscription_period_sync')
                or self.env.context.get('sale_write_from_compute')
                or not (period_fields | {'price_unit'}) & vals.keys()):
            return super().write(vals)
        others = self.browse()
        for line in self:
            line_vals = line._complete_period_price_vals(vals)
            if line_vals is None:
                others |= line
            else:
                super(SaleOrderLine, line).write(line_vals)
        if others:
            super(SaleOrderLine, others).write(vals)
        return True

    def _complete_period_price_vals(self, vals):
        """Keep the period price and the unit price of ``vals`` consistent.
        The period price wins when both are given.

        :return: the completed values, None if there is nothing to complete
        """
        self.ensure_one()
        product = self.product_id
        if vals.get('product_id'):
            product = product.browse(vals['product_id'])
        if (not product.recurring_invoice or self.display_type or self.is_downpayment
                or self.combo_item_id or self.order_id._get_plan_period_months() == 0):
            return None
        basis = (vals.get('subscription_price_basis') or self.subscription_price_basis
                 or product.subscription_price_basis or 'monthly')
        if 'subscription_period_price' in vals or 'subscription_price_basis' in vals:
            period_price = vals.get('subscription_period_price', self.subscription_period_price)
            return {
                'subscription_price_source': 'manual',
                **vals,
                'subscription_price_basis': basis,
                'price_unit': self._convert_period_price(period_price or 0.0, self.order_id, basis),
            }
        if not self.currency_id.compare_amounts(vals['price_unit'] or 0.0, self.price_unit):
            return None
        return {
            **vals,
            **self._get_period_vals_from_unit_price(
                vals['price_unit'] or 0.0, self.order_id, basis, 'manual'),
        }
