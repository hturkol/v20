# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2025 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import fields, models


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    l10n_tr_edi_note = fields.Text(
        string='EDI Note',
        help='When "Merge Lines" is enabled on the invoice, this text is written '
             'to the e-invoice UBL InvoiceLine Note element. On section lines the '
             'note is propagated to the merged UBL line (section note takes '
             'priority over the product line note).',
    )
    l10n_tr_edi_merge_lines = fields.Boolean(
        related='move_id.l10n_tr_edi_merge_lines',
        string='Merge Lines',
    )
