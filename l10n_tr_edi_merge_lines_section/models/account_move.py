# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2025 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import models

try:
    from odoo.addons.l10n_tr_edi_merge_lines.models.account_move import MERGE_DESC_KEY
    _HAS_MERGE_DESC_KEY = True
except ImportError:  # pragma: no cover - merge sürümü MERGE_DESC_KEY kullanmıyor
    MERGE_DESC_KEY = '_l10n_tr_edi_merge_desc'
    _HAS_MERGE_DESC_KEY = False

_SECTION_LABEL_MAP_KEY = '_l10n_tr_edi_merge_lines_section_map'


class AccountMove(models.Model):
    _inherit = 'account.move'

    # Satırlar UBL payload'ına bu display_type'lar hariç girer
    # (_edi_invoice_lines_payload ile aynı filtre).
    _EDI_PAYLOAD_EXCLUDED_DISPLAY_TYPES = (
        'line_subsection', 'line_section', 'line_note', 'cogs',
    )

    def _edi_invoice_lines_payload(self):
        self.ensure_one()
        # Odoo recordset'lerine attribute yazılamaz; section haritası
        # context üzerinden _edi_invoice_line_payload'a taşınır.
        labels = (
            self._edi_build_section_label_map()
            if self.l10n_tr_edi_merge_lines else {}
        )
        self = self.with_context(**{_SECTION_LABEL_MAP_KEY: labels})
        return super()._edi_invoice_lines_payload()

    def _edi_invoice_line_payload(self, line, line_number):
        payload = super()._edi_invoice_line_payload(line, line_number)
        if not payload or not isinstance(payload, dict):
            return payload
        if not self.l10n_tr_edi_merge_lines:
            return payload

        info = (
            (self.env.context.get(_SECTION_LABEL_MAP_KEY) or {}).get(line.id)
            or {}
        )
        section_label = info.get('label')

        # Section etiketini merge'in gruplama kanalına yazıyoruz:
        # - MERGE_DESC_KEY: sadece merge sürümü bu sabiti kullanıyorsa
        # - item.description SON satırı: 19.0 tarzı son-satır gruplaması
        if section_label:
            if _HAS_MERGE_DESC_KEY:
                payload[MERGE_DESC_KEY] = section_label

            item = payload.setdefault('item', {})
            description = (item.get('description') or item.get('name') or '').strip()
            item['description'] = (
                f'{description}\n{section_label}' if description else section_label
            )

        # Not önceliği: section notu > satır notu > section'daki ilk dolu
        # satır notu > line.name'den türetilen
        note = (
            info.get('note')
            or line.l10n_tr_edi_note
            or info.get('first_note')
            or ''
        ).strip()
        if note:
            payload['note'] = note
        elif section_label and not payload.get('note'):
            # Birleşen satırın adı section olur; ürün bilgisini note'ta koru.
            payload['note'] = (
                (line.name or '').strip()
                or (payload.get('item') or {}).get('name')
                or ''
            )
        return payload

    def _edi_build_section_label_map(self):
        """invoice_line_id -> {'label': ..., 'note': ...} eşlemesi kurar.

        Section üyeliği faturadaki görsel sırayla (sequence) belirlenir;
        id sırası güvenilmez çünkü section sonradan eklenince id'si
        altındaki ürünlerden büyük olabilir. section/subsection
        satırları görüldükçe güncellenen etiket ve not, altlarındaki
        ürün satırlarına atanır. Alt bölüm notu section notunu ezer.
        """
        self.ensure_one()
        labels = {}
        section = subsection = None
        section_note = sub_note = ''
        # Her section grubunun üyelerini topla; section notu boşken
        # grubun en üstündeki dolu satır notunu fallback olarak kullanacağız.
        groups = []
        members = []

        def flush_group():
            if members:
                groups.append(members)
                members.clear()

        for inv_line in self.invoice_line_ids.sorted(lambda l: (l.sequence, l.id)):
            display_type = inv_line.display_type
            if display_type == 'line_section':
                flush_group()
                section = (inv_line.name or '').strip()
                section_note = (inv_line.l10n_tr_edi_note or '').strip()
                subsection = None
                sub_note = ''
            elif display_type == 'line_subsection':
                subsection = (inv_line.name or '').strip()
                sub_note = (inv_line.l10n_tr_edi_note or '').strip()
            elif display_type not in self._EDI_PAYLOAD_EXCLUDED_DISPLAY_TYPES:
                label = ' - '.join(x for x in (section, subsection) if x)
                note = sub_note or section_note
                line_note = (inv_line.l10n_tr_edi_note or '').strip()
                if label or note:
                    info = {'label': label, 'note': note, 'first_note': ''}
                    labels[inv_line.id] = info
                    members.append((info, line_note))
        flush_group()

        for group in groups:
            first_note = next(
                (n for _, n in group if n), ''
            )
            for info, _ in group:
                info['first_note'] = first_note
        return labels
