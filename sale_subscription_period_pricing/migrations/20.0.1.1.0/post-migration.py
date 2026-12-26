# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
"""Initialize subscription_period_months for existing orders.

Orders that already have a recurring plan keep prices expressed in that
plan's billing period, so the tracked period is set to the plan length.
Orders without a plan keep 0 (prices in the price basis period).
"""


def migrate(cr, version):
    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    if 'subscription_period_months' not in env['sale.order']._fields:
        return

    def period_months(plan):
        value = plan.billing_period_value or 0
        unit = plan.billing_period_unit or ''
        if unit == 'year':
            return value * 12
        if unit == 'month':
            return value
        return 0

    for order in env['sale.order'].search([('plan_id', '!=', False)]):
        order.subscription_period_months = period_months(order.plan_id)
