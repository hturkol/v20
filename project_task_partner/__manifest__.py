# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
{
    "name": "Project Task Partner",
    "summary": "Select one or multiple business partners on project tasks",
    "version": "20.0.1.1.0",
    "development_status": "Production/Stable",
    "author": "Projet İş Çözümleri Ltd. Şti.",
    "website": "https://projet.solutions",
    "category": "Services/Project",
    "license": "Other proprietary",
    "depends": ["project"],
    "data": [
        "security/ir.model.access.csv",
        "data/project_task_server_actions.xml",
        "views/project_task_views.xml",
        "wizards/project_task_template_wizard_views.xml",
    ],
    "installable": True,
    "sequence": 1455,
    "maintainer": "Projet İş Çözümleri Ltd. Şti.",
}
