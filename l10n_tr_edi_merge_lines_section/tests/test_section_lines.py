# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2025 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo.fields import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestMergeLinesSection(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.product = cls.env['product.product'].create({
            'name': 'Test Service',
            'list_price': 100.0,
            'type': 'service',
            'invoice_policy': 'order',
        })
        cls.partner = cls.env['res.partner'].create({'name': 'Test Partner'})
        cls.journal = cls.env['account.journal'].search(
            [('type', '=', 'sale'), ('company_id', '=', cls.company.id)], limit=1,
        )
        tax_group = cls.env['account.tax.group'].create({
            'name': 'Test KDV %20 Section',
            'code': '0015',
            'company_id': cls.company.id,
        })
        cls.tax = cls.env['account.tax'].create({
            'name': 'Test KDV %20 Satış Section',
            'amount': 20.0,
            'amount_type': 'percent',
            'type_tax_use': 'sale',
            'tax_group_id': tax_group.id,
            'company_id': cls.company.id,
        })

    def _product_line(self, name, qty, price, note=None):
        vals = {
            'product_id': self.product.id,
            'name': name,
            'quantity': qty,
            'price_unit': price,
        }
        if note:
            vals['l10n_tr_edi_note'] = note
        if self.tax:
            vals['tax_ids'] = [(6, 0, self.tax.ids)]
        return Command.create(vals)

    def _create_invoice(self, merge, commands):
        return self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'journal_id': self.journal.id,
            'l10n_tr_edi_merge_lines': merge,
            'invoice_line_ids': commands,
        })

    def test_section_products_merge_into_single_line(self):
        move = self._create_invoice(True, [
            Command.create({'display_type': 'line_section', 'name': 'Danışmanlık'}),
            self._product_line('Hizmet A', 1, 100),
            self._product_line('Hizmet B', 2, 50),
        ])
        lines = move._edi_invoice_lines_payload()
        self.assertEqual(len(lines), 1, 'Section products should merge into one line')
        self.assertEqual(lines[0]['item']['name'], 'Danışmanlık')
        self.assertEqual(lines[0]['line_extension_amount'], 200.0)

    def test_section_merge_flag_off(self):
        move = self._create_invoice(False, [
            Command.create({'display_type': 'line_section', 'name': 'Danışmanlık'}),
            self._product_line('Hizmet A', 1, 100),
            self._product_line('Hizmet B', 2, 50),
        ])
        lines = move._edi_invoice_lines_payload()
        self.assertEqual(len(lines), 2)
        names = {l['item']['name'] for l in lines}
        self.assertNotIn('Danışmanlık', names)

    def test_different_sections_stay_separate(self):
        move = self._create_invoice(True, [
            Command.create({'display_type': 'line_section', 'name': 'Danışmanlık'}),
            self._product_line('Hizmet A', 1, 100),
            Command.create({'display_type': 'line_section', 'name': 'Lojistik'}),
            self._product_line('Hizmet B', 2, 50),
        ])
        lines = move._edi_invoice_lines_payload()
        self.assertEqual(len(lines), 2)
        self.assertEqual(
            {l['item']['name'] for l in lines}, {'Danışmanlık', 'Lojistik'},
        )

    def test_lines_outside_section_merge_normally(self):
        # Section'dan ÖNCE gelen satırlar sectionsız kalır ve
        # kendi açıklamalarıyla normal şekilde birleşir.
        move = self._create_invoice(True, [
            self._product_line('Danışmanlık Hizmeti', 2, 100),
            self._product_line('Danışmanlık Hizmeti', 3, 100),
            Command.create({'display_type': 'line_section', 'name': 'Danışmanlık'}),
            self._product_line('Hizmet A', 1, 100),
        ])
        lines = move._edi_invoice_lines_payload()
        self.assertEqual(len(lines), 2)
        section_line = next(l for l in lines if l['item']['name'] == 'Danışmanlık')
        self.assertEqual(section_line['line_extension_amount'], 100.0)
        other = next(l for l in lines if l['item']['name'] == 'Danışmanlık Hizmeti')
        self.assertEqual(other['line_extension_amount'], 500.0)

    def test_section_note_propagates_to_merged_line(self):
        move = self._create_invoice(True, [
            Command.create({
                'display_type': 'line_section',
                'name': 'Danışmanlık',
                'l10n_tr_edi_note': 'Dönem: 01.12.2026 - 01.03.2027',
            }),
            self._product_line('Hizmet A', 1, 100),
            self._product_line('Hizmet B', 2, 50),
        ])
        lines = move._edi_invoice_lines_payload()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0].get('note'), 'Dönem: 01.12.2026 - 01.03.2027')

    def test_section_note_overrides_line_note(self):
        move = self._create_invoice(True, [
            Command.create({
                'display_type': 'line_section',
                'name': 'Danışmanlık',
                'l10n_tr_edi_note': 'Section Notu',
            }),
            self._product_line('Hizmet A', 1, 100, note='Satır Notu'),
        ])
        lines = move._edi_invoice_lines_payload()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0].get('note'), 'Section Notu')

    def test_line_note_outside_section(self):
        move = self._create_invoice(True, [
            self._product_line('Hizmet A', 1, 100, note='Satır Notu'),
        ])
        lines = move._edi_invoice_lines_payload()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0].get('note'), 'Satır Notu')

    def test_note_ignored_when_merge_flag_off(self):
        move = self._create_invoice(False, [
            Command.create({
                'display_type': 'line_section',
                'name': 'Danışmanlık',
                'l10n_tr_edi_note': 'Section Notu',
            }),
            self._product_line('Hizmet A', 1, 100, note='Satır Notu'),
        ])
        lines = move._edi_invoice_lines_payload()
        for line in lines:
            self.assertNotIn('Section Notu', line.get('note') or '')
            self.assertNotIn('Satır Notu', line.get('note') or '')
