# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2025 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import models


class AccountMove(models.Model):
    _inherit = 'account.move'

    # Satırlar UBL payload'ına bu display_type'lar hariç girer
    # (_edi_invoice_lines_payload ile aynı filtre).
    _EDI_PAYLOAD_EXCLUDED_DISPLAY_TYPES = (
        'line_subsection', 'line_section', 'line_note', 'cogs',
    )

    def _edi_invoice_lines_payload(self):
        self.ensure_one()
        if self.l10n_tr_edi_merge_lines:
            self._edi_section_label_map = self._edi_build_section_label_map()
        else:
            self._edi_section_label_map = {}
        return super()._edi_invoice_lines_payload()

    def _edi_invoice_line_payload(self, line, line_number):
        payload = super()._edi_invoice_line_payload(line, line_number)
        if not payload:
            return payload

        section_label = (getattr(self, '_edi_section_label_map', None) or {}).get(line.id)
        if not section_label:
            return payload

        item = payload.setdefault('item', {})
        description = (item.get('description') or item.get('name') or '').strip()
        # Section etiketi açıklamanın SON satırı olmalı: merge addon'u
        # gruplamayı item.description'ın son satırından yapıyor.
        item['description'] = (
            f'{description}\n{section_label}' if description else section_label
        )
        # Birleşen satırın adı section olur; ürün bilgisini note'ta koru.
        if not payload.get('note'):
            payload['note'] = (line.name or '').strip() or item.get('name') or ''
        return payload

    def _edi_build_section_label_map(self):
        """invoice_line_id -> 'Section - Alt Bölüm' etiketi eşlemesi kurar.

        Payload üretimiyle aynı sırayı (id) kullanır; section/subsection
        satırları görüldükçe güncellenen etiket, altlarındaki ürün
        satırlarına atanır.
        """
        self.ensure_one()
        labels = {}
        section = subsection = None
        for inv_line in self.invoice_line_ids.sorted('id'):
            display_type = inv_line.display_type
            if display_type == 'line_section':
                section = (inv_line.name or '').strip()
                subsection = None
            elif display_type == 'line_subsection':
                subsection = (inv_line.name or '').strip()
            elif display_type not in self._EDI_PAYLOAD_EXCLUDED_DISPLAY_TYPES:
                label = ' - '.join(x for x in (section, subsection) if x)
                if label:
                    labels[inv_line.id] = label
        return labels
