# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import api, fields, models
from odoo.tools import float_round


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    subscription_price_basis = fields.Selection(
        [('monthly', 'Monthly'), ('yearly', 'Yearly')],
        string='Subscription Price Basis',
        help='Period the entered price refers to. Defaults to the order '
             'Price Basis; override per line when mixing monthly and '
             'yearly prices on the same order.')

    subscription_period_months = fields.Integer(
        string='Subscription Period (Months)', default=0,
        help='Billing period length in months that price_unit currently '
             'represents. 0 means not classified yet (the line or order '
             'price basis is used).')

    def _is_subscription_priced_line(self):
        self.ensure_one()
        return bool(
            self.product_id
            and self.recurring_invoice
            and not self.display_type
        )

    def _entry_price_months(self):
        """Period (months) an unclassified price was entered in."""
        self.ensure_one()
        basis = self.subscription_price_basis or self.order_id.price_basis
        return 12 if basis == 'yearly' else 1

    def _has_plan_price_rule(self):
        """Whether the product defines a subscription price for the
        order's recurring plan (Recurring Prices tab). Such lines are
        priced by Odoo itself and must not be converted."""
        self.ensure_one()
        order = self.order_id
        if not order.plan_id or not self.product_id:
            return False
        return any(
            rule.plan_id == order.plan_id
            for rule in self.product_id.product_tmpl_id.subscription_rule_ids
        )

    @api.onchange('subscription_price_basis')
    def _onchange_subscription_price_basis(self):
        # Re-declare the current price in the newly selected basis
        # period and normalize it to the order's billing period.
        for line in self:
            order = line.order_id
            if not order or not line._is_subscription_priced_line():
                continue
            target = order._target_price_months()
            if line._has_plan_price_rule():
                line.subscription_period_months = target
                continue
            basis = line.subscription_price_basis or order.price_basis
            entry = 12 if basis == 'yearly' else 1
            if entry != target and line.price_unit:
                line.price_unit = float_round(
                    line.price_unit * target / entry,
                    precision_rounding=order.currency_id.rounding)
            line.subscription_period_months = target
