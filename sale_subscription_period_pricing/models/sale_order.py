# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
import logging

from odoo import api, fields, models
from odoo.tools import float_compare, float_round

_logger = logging.getLogger(__name__)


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

    @api.onchange('plan_id', 'price_basis')
    def _onchange_subscription_period_pricing(self):
        warning = False
        for order in self:
            plan_months = order._get_plan_period_months()
            # Months the current prices are expressed in: the tracked
            # subscription period, or the price basis period when no
            # conversion has been applied yet.
            old_months = (
                order.subscription_period_months
                or order._get_basis_months())
            new_months = plan_months or order._get_basis_months()
            debug = [
                'plan=%s pm=%s tracked=%s old=%s new=%s basis=%s' % (
                    order.plan_id.name, plan_months,
                    order.subscription_period_months,
                    old_months, new_months, order.price_basis)]
            if new_months != old_months:
                factor = new_months / old_months
                rounding = order.currency_id.rounding
                for line in order.order_line:
                    is_sub = line._is_subscription_priced_line()
                    debug.append(
                        'line %s price=%s sub=%s' % (
                            line.id, line.price_unit, is_sub))
                    if not is_sub:
                        continue
                    new_price = float_round(
                        line.price_unit * factor,
                        precision_rounding=rounding)
                    debug.append('  -> %s' % new_price)
                    if float_compare(
                            new_price, line.price_unit,
                            precision_digits=order.currency_id.decimal_places):
                        line.price_unit = new_price
            order.subscription_period_months = plan_months
            if order.plan_id and not plan_months:
                warning = True
            _logger.info('[sale_subscription_period_pricing] %s',
                         ' | '.join(debug))
            try:
                order.message_post(body='[dbg] ' + ' | '.join(debug))
            except Exception:
                pass
        if warning:
            return {'warning': {
                'title': self.env._('Unsupported billing period'),
                'message': self.env._(
                    'The selected recurring plan is not month/year based; '
                    'subscription prices were left unchanged.'),
            }}
