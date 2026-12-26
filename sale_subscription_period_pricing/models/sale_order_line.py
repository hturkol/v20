# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _is_subscription_priced_line(self):
        self.ensure_one()
        return bool(
            self.product_id
            and self.recurring_invoice
            and not self.display_type
        )
