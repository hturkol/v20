# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.fields import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestLinkedCompanies(AccountTestInvoicingCommon):

    @classmethod
    def get_default_groups(cls):
        return super().get_default_groups() | cls.env.ref('sales_team.group_sale_salesman')

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.group_co = cls.env['res.partner'].create({
            'name': 'MTR Group Holding',
            'vat': 'TR1111111111',
            'street': 'Holding Street 1',
            'city': 'Istanbul',
        })
        cls.cari = cls.env['res.partner'].create({
            'name': 'Linked Cari A',
            'is_linked_company': True,
            'vat': 'TR2222222222',
            'street': 'Cari Street 5',
            'city': 'Izmir',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Service',
            'type': 'service',
            'list_price': 100.0,
        })

    def _create_order(self, partner):
        return self.env['sale.order'].create({
            'partner_id': partner.id,
            'order_line': [
                Command.create({
                    'product_id': self.product.id,
                    'product_uom_qty': 1.0,
                    'price_unit': 100.0,
                }),
            ],
        })

    def test_link_independent_company(self):
        """A linked company keeps its own commercial entity under the parent."""
        self.cari.parent_id = self.group_co
        self.assertEqual(self.cari.commercial_partner_id, self.cari)
        self.assertEqual(self.cari.vat, 'TR2222222222')
        self.assertEqual(self.cari.type, 'other')
        self.assertEqual(self.cari.street, 'Cari Street 5')
        self.assertEqual(self.group_co.commercial_partner_id, self.group_co)

    def test_link_with_accounting_history(self):
        """The core same-VAT guard is bypassed for linked companies and
        journal items are not repartnered."""
        invoice = self.init_invoice(
            'out_invoice', partner=self.cari, products=[self.product], post=True)
        self.cari.parent_id = self.group_co
        self.assertEqual(self.cari.parent_id, self.group_co)
        self.assertEqual(
            invoice.line_ids.partner_id, self.cari,
            'Journal items must stay on the linked company')

    def test_regular_contact_guard_preserved(self):
        """Non-linked partners still hit the core same-VAT guard."""
        regular = self.env['res.partner'].create({
            'name': 'Plain Contact', 'vat': 'TR3333333333',
        })
        self.init_invoice(
            'out_invoice', partner=regular, products=[self.product], post=True)
        with self.assertRaises(UserError):
            regular.parent_id = self.group_co

    def test_smart_button_aggregation(self):
        """child_of counters on the parent include the linked company's docs."""
        self.cari.parent_id = self.group_co
        self._create_order(self.cari)
        self._create_order(self.group_co)
        self.group_co.invalidate_recordset()
        self.assertEqual(self.group_co.sale_order_count, 2)
        self.assertEqual(self.cari.sale_order_count, 1)

    def test_invoice_action_aggregation(self):
        self.cari.parent_id = self.group_co
        invoice = self.init_invoice(
            'out_invoice', partner=self.cari, products=[self.product], post=True)
        action = self.group_co.action_view_partner_invoices()
        found = self.env['account.move'].search(action['domain'])
        self.assertIn(invoice, found)

    def test_flag_removal_blocked_while_linked(self):
        self.cari.parent_id = self.group_co
        with self.assertRaises(ValidationError):
            self.cari.is_linked_company = False

    def test_unlink_then_unflag(self):
        self.cari.parent_id = self.group_co
        self.cari.parent_id = False
        self.cari.is_linked_company = False
        self.assertEqual(self.cari.commercial_partner_id, self.cari)

    def test_cycle_blocked(self):
        self.cari.parent_id = self.group_co
        with self.assertRaises(ValidationError):
            self.group_co.parent_id = self.cari

    def test_group_company_on_documents(self):
        self.cari.parent_id = self.group_co
        order = self._create_order(self.cari)
        self.assertEqual(order.group_company_id, self.group_co)
        invoice = self.init_invoice(
            'out_invoice', partner=self.cari, products=[self.product], post=True)
        self.assertEqual(invoice.group_company_id, self.group_co)

    def test_group_company_is_top_of_hierarchy(self):
        """Group Company is the top-level ancestor: the group itself, addresses
        of a linked company, a regular firm's contacts, nested groups."""
        self.cari.parent_id = self.group_co
        cari_invoice_addr = self.env['res.partner'].create({
            'name': 'Cari Billing', 'type': 'invoice', 'parent_id': self.cari.id,
        })
        firm = self.env['res.partner'].create({'name': 'Standalone Firm', 'vat': 'TR7777777777'})
        firm_person = self.env['res.partner'].create({'name': 'Firm Person', 'parent_id': firm.id})
        expected = {
            self.group_co: self.group_co,
            self.cari: self.group_co,
            cari_invoice_addr: self.group_co,
            firm: firm,
            firm_person: firm,
        }
        for partner, group in expected.items():
            self.assertEqual(self._create_order(partner).group_company_id, group, partner.name)

        # nesting the group under a holding moves everything below it
        order = self._create_order(cari_invoice_addr)
        holding = self.env['res.partner'].create({'name': 'Holding', 'vat': 'TR8888888888'})
        self.group_co.write({'is_linked_company': True, 'parent_id': holding.id})
        self.assertEqual(order.group_company_id, holding)
        self.assertEqual(self.cari.group_company_id, holding)

    def test_group_company_follows_relink(self):
        self.cari.parent_id = self.group_co
        invoice = self.init_invoice(
            'out_invoice', partner=self.cari, products=[self.product], post=True)
        other_group = self.env['res.partner'].create({'name': 'Other Group', 'vat': 'TR9999999999'})
        self.cari.parent_id = other_group
        self.assertEqual(invoice.group_company_id, other_group)

    def test_flag_contact_with_history_blocked(self):
        """A child contact whose invoices are booked on the parent cannot be
        made independent: its history would be split."""
        contact = self.env['res.partner'].create({'name': 'Branch', 'parent_id': self.group_co.id})
        invoice = self.init_invoice(
            'out_invoice', partner=contact, products=[self.product], post=True)
        self.assertEqual(invoice.commercial_partner_id, self.group_co)
        with self.assertRaises(UserError):
            contact.is_linked_company = True
        self.assertFalse(contact.is_linked_company)
        self.assertEqual(contact.commercial_partner_id, self.group_co)

    def test_flag_contact_with_cancelled_history_allowed(self):
        contact = self.env['res.partner'].create({'name': 'Branch', 'parent_id': self.group_co.id})
        invoice = self.init_invoice('out_invoice', partner=contact, products=[self.product])
        invoice.button_cancel()
        contact.is_linked_company = True
        self.assertEqual(contact.commercial_partner_id, contact)

    def test_linked_company_is_company(self):
        """A linked company is a company even without a Tax ID, and its name
        is not prefixed with itself or the parent."""
        no_vat = self.env['res.partner'].create({
            'name': 'No VAT Cari', 'is_linked_company': True, 'parent_id': self.group_co.id,
        })
        self.assertTrue(no_vat.is_company)
        self.assertEqual(no_vat.commercial_partner_id, no_vat)
        self.assertEqual(no_vat.display_name, 'No VAT Cari')

    def test_parent_vat_not_synced_down(self):
        self.cari.parent_id = self.group_co
        self.group_co.vat = 'TR5555555555'
        self.assertEqual(self.cari.vat, 'TR2222222222')

    def test_contact_vat_synced_up_to_linked_company(self):
        """Contacts of a linked company still push synced commercial fields
        up to it, but no further than the linked company."""
        self.cari.parent_id = self.group_co
        person = self.env['res.partner'].create({'name': 'Cari Person', 'parent_id': self.cari.id})
        self.assertEqual(person.commercial_partner_id, self.cari)
        self.assertEqual(person.vat, 'TR2222222222')
        person.vat = 'TR4444444444'
        self.assertEqual(self.cari.vat, 'TR4444444444')
        self.assertEqual(self.group_co.vat, 'TR1111111111')

    def test_create_under_parent_keeps_own_address(self):
        linked = self.env['res.partner'].create({
            'name': 'Created Linked',
            'parent_id': self.group_co.id,
            'is_linked_company': True,
            'street': 'Own Street 9',
            'city': 'Ankara',
        })
        self.assertEqual(linked.type, 'other')
        self.assertEqual(linked.street, 'Own Street 9')
        self.assertEqual(self.group_co.street, 'Holding Street 1')
        self.group_co.street = 'Holding Street 2'
        self.assertEqual(linked.street, 'Own Street 9')

    def test_flag_existing_contact(self):
        """Flagging an existing child contact detaches it from address and
        commercial sync."""
        contact = self.env['res.partner'].create({'name': 'Branch', 'parent_id': self.group_co.id})
        self.assertEqual(contact.type, 'contact')
        contact.is_linked_company = True
        self.assertEqual(contact.type, 'other')
        self.assertEqual(contact.commercial_partner_id, contact)
        self.group_co.write({'street': 'Holding Street 3', 'vat': 'TR6666666666'})
        self.assertEqual(contact.street, 'Holding Street 1')
        self.assertNotEqual(contact.vat, 'TR6666666666')

    def test_linked_company_must_be_other_type(self):
        self.cari.parent_id = self.group_co
        with self.assertRaises(ValidationError):
            self.cari.type = 'contact'

    def test_link_requires_write_access(self):
        """The bypassed parent write still enforces access rights."""
        user = new_test_user(self.env, login='mtr_readonly', groups='base.group_user')
        with self.assertRaises(AccessError):
            self.cari.with_user(user).write({'parent_id': self.group_co.id})
        self.assertFalse(self.cari.parent_id)

    def test_only_accounting_manager_manages_linked_companies(self):
        """Users who may edit contacts but are not accounting administrators
        cannot flag, create or move independent companies; other edits work."""
        user = new_test_user(
            self.env, login='mtr_partner_manager',
            groups='base.group_user,base.group_partner_manager')
        self.cari.parent_id = self.group_co
        contact = self.env['res.partner'].create({'name': 'Branch', 'parent_id': self.group_co.id})
        other_group = self.env['res.partner'].create({'name': 'Other Group', 'vat': 'TR9999999999'})
        Partner = self.env['res.partner'].with_user(user)

        with self.assertRaises(AccessError):
            contact.with_user(user).is_linked_company = True
        with self.assertRaises(AccessError):
            Partner.create({'name': 'New Linked', 'is_linked_company': True,
                            'parent_id': self.group_co.id})
        with self.assertRaises(AccessError):
            self.cari.with_user(user).parent_id = other_group
        self.assertEqual(self.cari.parent_id, self.group_co)

        # unrelated edits, and writes that leave the flag as it is, still work
        self.cari.with_user(user).write({'phone': '+90 555 000 00 00', 'is_linked_company': True})
        contact.with_user(user).write({'type': 'invoice', 'is_linked_company': False})
        Partner.create({'name': 'Plain Contact', 'parent_id': self.group_co.id})

    def test_link_is_logged(self):
        self.cari.parent_id = self.group_co
        self.assertTrue(any(
            'MTR Group Holding' in str(message.body) for message in self.cari.message_ids))
