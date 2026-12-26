# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import api, fields, models
from odoo.tools import float_compare, float_round


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    price_basis = fields.Selection(
        [('monthly', 'Monthly'), ('yearly', 'Yearly')],
        string='Price Basis', default='monthly',
        help='The period the entered prices refer to. When a Recurring '
             'Plan is selected, subscription product prices are converted '
             'to that plan\'s billing period automatically.')

    def _get_plan_period_months(self):
        """Length of the recurring plan period in months (0 if none or
        the plan is not month/year based)."""
        self.ensure_one()
        plan = self.plan_id
        if not plan:
            return 0
        value = plan.billing_period_value or 0
        unit = plan.billing_period_unit or ''
        if unit == 'year':
            return value * 12
        if unit == 'month':
            return value
        return 0

    def _get_basis_months(self):
        self.ensure_one()
        return 12 if self.price_basis == 'yearly' else 1

    def _subscription_price_factor(self):
        """Multiplier turning a base price into the billed period price."""
        self.ensure_one()
        months = self._get_plan_period_months()
        if not months:
            return 1.0
        return months / self._get_basis_months()

    @api.onchange('plan_id', 'price_basis')
    def _onchange_subscription_period_pricing(self):
        warning = False
        for order in self:
            factor = order._subscription_price_factor()
            rounding = order.currency_id.rounding
            for line in order.order_line:
                if not line._is_subscription_priced_line():
                    continue
                base = line.subscription_base_price or line.price_unit
                new_price = float_round(base * factor, precision_rounding=rounding)
                if float_compare(
                        new_price, line.price_unit,
                        precision_digits=order.currency_id.decimal_places):
                    line.price_unit = new_price
            if order.plan_id and not order._get_plan_period_months():
                warning = True
        if warning:
            return {'warning': {
                'title': self.env._('Unsupported billing period'),
                'message': self.env._(
                    'The selected recurring plan is not month/year based; '
                    'subscription prices were left unchanged.'),
            }}
