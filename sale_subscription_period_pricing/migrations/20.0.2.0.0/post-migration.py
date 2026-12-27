# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
import logging

from odoo import SUPERUSER_ID, api

from odoo.addons.sale_subscription_period_pricing.hooks import init_period_prices

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    init_period_prices(env)
    # Earlier versions could multiply a price several times. That cannot be
    # detected reliably, so list the open quotations to be checked by hand.
    orders = env['sale.order'].search([
        ('state', 'in', ('draft', 'sent')),
        ('plan_id', '!=', False),
        ('order_line.product_id.recurring_invoice', '=', True),
    ])
    if orders:
        _logger.warning(
            'Check the subscription prices of these %s open quotations: %s',
            len(orders), ', '.join(orders.mapped('name')))
