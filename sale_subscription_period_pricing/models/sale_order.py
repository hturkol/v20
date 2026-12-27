# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import api, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _get_plan_period_months(self):
        """Months billed at once by the recurring plan.

        :return: None without a plan, 0 when the plan is not month/year based
        """
        self.ensure_one()
        plan = self.plan_id
        if not plan:
            return None
        months = {'month': 1, 'year': 12}.get(plan.billing_period_unit, 0)
        return months * (plan.billing_period_value or 0)

    @api.onchange('plan_id')
    def _onchange_plan_id_period_price(self):
        if self.env.context.get('sale_onchange_first_call'):
            return None
        self.order_line._update_price_for_plan()
        if self._get_plan_period_months() == 0:
            return {'warning': {
                'title': self.env._('Unsupported billing period'),
                'message': self.env._(
                    'The selected recurring plan is not month/year based; '
                    'subscription prices were left unchanged.'),
            }}
        return None

    @api.onchange('pricelist_id')
    def _onchange_pricelist_id_recompute_prices(self):
        # Choosing another pricelist is an explicit request for its prices
        # (and possibly its currency), so entered prices are replaced too.
        self = self.with_context(subscription_replace_manual_price=True)
        return super(SaleOrder, self)._onchange_pricelist_id_recompute_prices()

    def write(self, vals):
        if 'plan_id' not in vals:
            return super().write(vals)
        previous_plans = {order: order.plan_id for order in self}
        result = super().write(vals)
        for order, plan in previous_plans.items():
            if order.plan_id != plan:
                order.order_line._update_price_for_plan()
        return result
