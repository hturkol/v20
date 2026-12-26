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

    def _target_price_months(self):
        """Period length (months) prices should represent for the
        currently selected plan (or price basis when no plan)."""
        self.ensure_one()
        return self._get_plan_period_months() or self._get_basis_months()

    def _has_pending_period_pricing(self):
        """Whether any subscription line price is not yet expressed in
        the target billing period."""
        self.ensure_one()
        target = self._target_price_months()
        return any(
            line._is_subscription_priced_line()
            and (line.subscription_period_months
                 or line._entry_price_months()) != target
            for line in self.order_line
        )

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
            elif order._has_pending_period_pricing():
                order._apply_period_pricing()
                warning = {
                    'title': self.env._('Subscription prices updated'),
                    'message': self.env._(
                        'The billing period changed — subscription prices '
                        'were converted accordingly.'),
                }
        if warning:
            return {'warning': warning}

    @api.onchange('order_line')
    def _onchange_order_line_period_pricing(self):
        # Classify/convert subscription lines as they are added or
        # edited, so mixed monthly/yearly entries normalize to the
        # current billing period immediately.
        for order in self:
            order._apply_period_pricing()

    def _apply_period_pricing(self):
        """Convert subscription line prices to the current billing
        period. Each line is converted from the period its price_unit
        currently represents; lines already in the target period are
        left untouched. Safe to call repeatedly."""
        self.ensure_one()
        target = self._target_price_months()
        rounding = self.currency_id.rounding
        for line in self.order_line:
            if not line._is_subscription_priced_line():
                continue
            current = (line.subscription_period_months
                       or line._entry_price_months())
            if line.subscription_period_months and current == target:
                continue
            if current != target:
                factor = target / current
                new_price = float_round(
                    line.price_unit * factor,
                    precision_rounding=rounding)
                if float_compare(
                        new_price, line.price_unit,
                        precision_digits=self.currency_id.decimal_places):
                    line.price_unit = new_price
            line.subscription_period_months = target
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
