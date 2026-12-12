# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def action_view_tickets(self):
        self.ensure_one()
        return self.product_tmpl_id.action_view_tickets()

    def action_view_tasks(self):
        self.ensure_one()
        return self.product_tmpl_id.action_view_tasks()
