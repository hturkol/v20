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

    subscription_period_months = fields.Integer(
        string='Subscription Period (Months)', default=0,
        help='Billing period length in months that the current line '
             'prices are expressed in. 0 means prices are in the Price '
             'Basis period (used internally for plan conversions).')

    period_pricing_pending = fields.Boolean(
        compute='_compute_period_pricing_pending',
        help='Whether subscription line prices still need to be converted '
             'to the selected recurring plan billing period.')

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

    def _current_price_months(self):
        """Period length (months) the current line prices represent."""
        self.ensure_one()
        return self.subscription_period_months or self._get_basis_months()

    def _target_price_months(self):
        """Period length (months) prices should represent for the
        currently selected plan (or price basis when no plan)."""
        self.ensure_one()
        return self._get_plan_period_months() or self._get_basis_months()

    def _compute_period_pricing_pending(self):
        for order in self:
            order.period_pricing_pending = (
                order._target_price_months() != order._current_price_months())

    @api.onchange('plan_id', 'price_basis')
    def _onchange_subscription_period_pricing(self):
        warning = None
        for order in self:
            if order.plan_id and not order._get_plan_period_months():
                warning = {
                    'title': self.env._('Unsupported billing period'),
                    'message': self.env._(
                        'The selected recurring plan is not month/year '
                        'based; subscription prices were left unchanged.'),
                }
            elif order.period_pricing_pending:
                warning = {
                    'title': self.env._('Subscription prices pending'),
                    'message': self.env._(
                        'The recurring plan or price basis changed. '
                        'Subscription prices have not been updated yet — '
                        'click "Apply Period Pricing" to recalculate '
                        'them.'),
                }
        if warning:
            return {'warning': warning}

    def _apply_period_pricing(self):
        """Convert subscription line prices to the current billing
        period. Safe to call repeatedly: it is a no-op when prices
        already match the target period."""
        self.ensure_one()
        old_months = self._current_price_months()
        new_months = self._target_price_months()
        if new_months == old_months:
            return
        factor = new_months / old_months
        rounding = self.currency_id.rounding
        for line in self.order_line:
            if not line._is_subscription_priced_line():
                continue
            new_price = float_round(
                line.price_unit * factor, precision_rounding=rounding)
            if float_compare(
                    new_price, line.price_unit,
                    precision_digits=self.currency_id.decimal_places):
                line.price_unit = new_price
        self.subscription_period_months = self._get_plan_period_months()

    def action_apply_subscription_period_pricing(self):
        for order in self:
            order._apply_period_pricing()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': self.env._('Prices updated'),
                'message': self.env._(
                    'Subscription prices were converted to the selected '
                    'billing period.'),
                'type': 'success',
                'sticky': False,
            },
        }

    def action_confirm(self):
        # Apply any pending period conversion so confirmed orders always
        # bill subscription lines in the selected plan's period.
        for order in self:
            order._apply_period_pricing()
        return super().action_confirm()
