# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import fields, models


class HelpdeskTicket(models.Model):
    _inherit = 'helpdesk.ticket'

    product_tmpl_id = fields.Many2one(
        comodel_name='product.template',
        string='Product',
        index=True,
        tracking=True,
        help='Product this ticket relates to. Used to report tickets per product.',
    )
