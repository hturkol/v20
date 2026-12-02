# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
{
    "name": "Product Ticket & Task Link",
    "summary": "Track which product generated helpdesk tickets and project tasks",
    "version": "20.0.1.0.0",
    "development_status": "Production/Stable",
    "author": "Projet İş Çözümleri Ltd. Şti.",
    "website": "https://projet.solutions",
    "category": "Services",
    "license": "Other proprietary",
    "depends": ["helpdesk", "project", "product"],
    "data": [
        "views/helpdesk_ticket_views.xml",
        "views/project_task_views.xml",
        "views/product_template_views.xml",
    ],
    "installable": True,
    "sequence": 1454,
    "maintainer": "Projet İş Çözümleri Ltd. Şti.",
}
