# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Carry the order-level period tracking over to subscription lines
    so per-line conversion keeps working for existing orders."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    orders = env['sale.order'].search([
        ('subscription_period_months', '>', 0),
    ])
    for order in orders:
        lines = order.order_line.filtered(
            lambda l: l._is_subscription_priced_line()
            and not l.subscription_period_months)
        lines.subscription_period_months = order.subscription_period_months
    _logger.info(
        'sale_subscription_period_pricing: initialized per-line period '
        'tracking for %s orders', len(orders))
