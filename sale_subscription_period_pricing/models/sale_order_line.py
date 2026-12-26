# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import api, fields, models
from odoo.tools import float_compare, float_round


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    subscription_base_price = fields.Float(
        string='Base Price', digits='Product Price',
        help='Price in the order\'s Price Basis period (monthly or yearly). '
             'Converted to the billing period price when a Recurring '
             'Plan is selected.')

    def _is_subscription_priced_line(self):
        self.ensure_one()
        return bool(
            self.product_id
            and self.recurring_invoice
            and not self.display_type
        )

    @api.onchange('price_unit')
    def _onchange_price_unit_sync_base(self):
        """Keep the base price in sync when Unit Price is edited directly:
        without a plan it is the base itself; with a plan it is the billed
        period price, so the base is derived back."""
        for line in self:
            if not line._is_subscription_priced_line() or not line.order_id:
                continue
            order = line.order_id
            months = order._get_plan_period_months()
            if months:
                base = line.price_unit * order._get_basis_months() / months
            else:
                base = line.price_unit
            if float_compare(base, line.subscription_base_price,
                             precision_digits=6):
                line.subscription_base_price = base

    @api.onchange('subscription_base_price')
    def _onchange_base_price_sync_unit(self):
        """Recompute the billed period price when the base price changes."""
        for line in self:
            if not line._is_subscription_priced_line() or not line.order_id:
                continue
            order = line.order_id
            new_price = float_round(
                line.subscription_base_price * order._subscription_price_factor(),
                precision_rounding=order.currency_id.rounding)
            if float_compare(new_price, line.price_unit,
                             precision_digits=order.currency_id.decimal_places):
                line.price_unit = new_price
