# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2025 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
{
    'name': 'L10n TR EDI Merge Lines Section',
    'version': '20.0.1.0.0',
    'category': 'Localization/Turkey',
    'summary': 'Distribute invoice section titles into e-invoice line descriptions',
    'description': """
L10n TR EDI Merge Lines Section
===============================
Distribute invoice section titles into e-invoice UBL line descriptions.

Features:
* Requires "Merge Lines" (l10n_tr_edi_merge_lines) to be enabled on the invoice
* Product lines under a section get the section title appended to their
  UBL item description
* The section title becomes the last description line, which is the merge
  grouping key — so all products under the same section (same tax/UoM)
  collapse into a single UBL InvoiceLine named after the section
* Adds an "EDI Note" field on invoice lines and section lines; when
  "Merge Lines" is enabled the note is written to the UBL InvoiceLine
  Note element (section note takes priority over the line note)
* Only affects the e-invoice UBL XML output; invoice lines are untouched
    """,
    'author': 'Projet İş Çözümleri Ltd. Şti.',
    'website': 'https://projet.solutions',
    'license': 'Other proprietary',
    'sequence': 1455,
    'maintainer': 'Projet İş Çözümleri Ltd. Şti.',
    'depends': [
        'l10n_tr_edi_merge_lines',
    ],
    'data': [
        'views/account_move_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
