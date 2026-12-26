# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
{
    "name": "Sale Subscription Period Pricing",
    "summary": "Convert quotation prices to the recurring plan billing period",
    "version": "20.0.1.4.0",
    "development_status": "Production/Stable",
    "author": "Projet İş Çözümleri Ltd. Şti.",
    "website": "https://projet.solutions",
    "category": "Sales/Subscriptions",
    "license": "Other proprietary",
    "depends": ["sale_subscription"],
    "data": [
        "data/sale_order_server_actions.xml",
        "views/sale_order_views.xml",
    ],
    "installable": True,
    "sequence": 1455,
    "maintainer": "Projet İş Çözümleri Ltd. Şti.",
}
