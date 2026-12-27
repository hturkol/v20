# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
import logging

from odoo.tools.sql import column_exists

_logger = logging.getLogger(__name__)


def init_period_prices(env):
    """Describe the existing subscription prices as period prices.

    Unit prices are deliberately left untouched. Existing prices are marked
    as entered manually so no recomputation replaces them.
    """
    cr = env.cr
    # Only present when upgrading from a version below 20.0.2.0.0.
    order_basis = 'o.price_basis' if column_exists(cr, 'sale_order', 'price_basis') else 'NULL'
    cr.execute(f"""
        WITH line AS (
            SELECT l.id,
                   COALESCE(l.subscription_price_basis, {order_basis},
                            t.subscription_price_basis, 'monthly') AS basis,
                   CASE p.billing_period_unit
                       WHEN 'year' THEN 12 * p.billing_period_value
                       WHEN 'month' THEN p.billing_period_value
                   END AS months
              FROM sale_order_line l
              JOIN sale_order o ON o.id = l.order_id
              JOIN product_product pp ON pp.id = l.product_id
              JOIN product_template t ON t.id = pp.product_tmpl_id
         LEFT JOIN sale_subscription_plan p ON p.id = o.plan_id
             WHERE t.recurring_invoice
               AND l.display_type IS NULL
               AND l.subscription_price_source IS NULL
        )
        UPDATE sale_order_line l
           SET subscription_price_basis = line.basis,
               subscription_price_source = 'manual',
               subscription_period_price = CASE
                   WHEN line.months > 0 THEN
                       l.price_unit * (CASE line.basis WHEN 'yearly' THEN 12 ELSE 1 END)
                       / line.months::float8
                   ELSE l.price_unit
               END
          FROM line
         WHERE line.id = l.id
    """)
    _logger.info('Initialized the period price of %s subscription lines', cr.rowcount)
    env['sale.order.line'].invalidate_model()


def post_init_hook(env):
    init_period_prices(env)
