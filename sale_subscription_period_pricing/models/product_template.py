# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    subscription_price_basis = fields.Selection(
        [('monthly', 'Monthly'), ('yearly', 'Yearly')],
        string='Sales Price Period', default='monthly',
        help='Period the sales price of this subscription product refers to. '
             'Quotations derive the unit price from it for the selected '
             'recurring plan.')
