# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
{
    "name": "Sale Subscription Period Pricing",
    "summary": "Derive subscription unit prices from one monthly or yearly price",
    "version": "20.0.2.0.0",
    "development_status": "Production/Stable",
    "author": "Projet İş Çözümleri Ltd. Şti.",
    "website": "https://projet.solutions",
    "category": "Sales/Subscriptions",
    "license": "Other proprietary",
    "depends": ["sale_subscription"],
    "data": [
        "views/product_template_views.xml",
        "views/sale_order_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "sequence": 1455,
    "maintainer": "Projet İş Çözümleri Ltd. Şti.",
}
