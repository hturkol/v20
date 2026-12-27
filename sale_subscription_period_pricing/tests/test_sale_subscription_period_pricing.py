# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo.fields import Command
from odoo.tests import Form, TransactionCase, tagged

from odoo.addons.sale_subscription_period_pricing.hooks import init_period_prices


@tagged('post_install', '-at_install')
class TestSubscriptionPeriodPricing(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids += cls.env.ref('product.group_product_pricelist')
        cls.partner = cls.env['res.partner'].create({'name': 'Test Customer'})
        cls.product = cls.env['product.product'].create({
            'name': 'Subscription Service',
            'type': 'service',
            'recurring_invoice': True,
            'list_price': 100.0,
        })
        cls.one_time = cls.env['product.product'].create({
            'name': 'One Time Service',
            'type': 'service',
            'recurring_invoice': False,
            'list_price': 50.0,
        })
        cls.plan_monthly = cls.env['sale.subscription.plan'].create({
            'name': 'Test Monthly',
            'company_id': cls.env.company.id,
            'billing_period_value': 1,
            'billing_period_unit': 'month',
        })
        cls.plan_quarterly = cls.env['sale.subscription.plan'].create({
            'name': 'Test Quarterly',
            'company_id': cls.env.company.id,
            'billing_period_value': 3,
            'billing_period_unit': 'month',
        })
        cls.plan_yearly = cls.env['sale.subscription.plan'].create({
            'name': 'Test Yearly',
            'company_id': cls.env.company.id,
            'billing_period_value': 1,
            'billing_period_unit': 'year',
        })
        cls.plan_semiannual = cls.env['sale.subscription.plan'].create({
            'name': 'Test Semi-annual',
            'company_id': cls.env.company.id,
            'billing_period_value': 6,
            'billing_period_unit': 'month',
        })
        cls.plan_weekly = cls.env['sale.subscription.plan'].create({
            'name': 'Test Weekly',
            'company_id': cls.env.company.id,
            'billing_period_value': 1,
            'billing_period_unit': 'week',
        })

    def _new_order(self, plan=None, **line_vals):
        return self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'plan_id': plan.id if plan else False,
            'order_line': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 1, **line_vals})],
        })

    def _set_plan(self, order, plan):
        with Form(order) as form:
            form.plan_id = plan
        return order

    def _edit_line(self, order, **values):
        with Form(order) as form, form.order_line.edit(0) as line:
            for fname, value in values.items():
                setattr(line, fname, value)
        return order.order_line

    def _add_plan_price(self, plan, price):
        return self.env['product.pricelist.item'].create({
            'pricelist_id': self.env['product.pricelist'].create({'name': 'Plan prices'}).id,
            'applied_on': '1_product',
            'product_tmpl_id': self.product.product_tmpl_id.id,
            'compute_price': 'fixed',
            'fixed_price': price,
            'plan_id': plan.id,
        }).pricelist_id

    def assertPrice(self, line, unit, period, basis='monthly', source=None):
        self.assertAlmostEqual(line.price_unit, unit, 2)
        self.assertAlmostEqual(line.subscription_period_price, period, 2)
        self.assertEqual(line.subscription_price_basis, basis)
        if source:
            self.assertEqual(line.subscription_price_source, source)

    # --- The reported problem: prices changing on every edit ---
    def test_repeated_edits_in_one_form_do_not_compound(self):
        order = self._new_order()
        with Form(order) as form:
            form.plan_id = self.plan_yearly
            for number in range(3):
                with form.order_line.edit(0) as line:
                    line.name = 'Edit %s' % number
                    self.assertEqual(line.price_unit, 1200.0)
            form.client_order_ref = 'REF'
        self.assertPrice(order.order_line, 1200.0, 100.0, source='catalog')

    def test_repeated_saves_and_confirm_do_not_change_price(self):
        order = self._set_plan(self._new_order(), self.plan_yearly)
        for number in range(3):
            self._edit_line(order, name='Edit %s' % number, product_uom_qty=number + 1)
            self.assertPrice(order.order_line, 1200.0, 100.0)
        order.action_confirm()
        self.assertPrice(order.order_line, 1200.0, 100.0)

    def test_plan_switches_are_exact(self):
        order = self._new_order(subscription_period_price=1000.0, subscription_price_basis='yearly')
        for plan, expected in (
            (self.plan_monthly, 83.33), (self.plan_quarterly, 250.0),
            (self.plan_semiannual, 500.0), (self.plan_yearly, 1000.0),
            (self.plan_monthly, 83.33), (self.plan_yearly, 1000.0),
        ):
            self._set_plan(order, plan)
            self.assertPrice(order.order_line, expected, 1000.0, 'yearly', 'manual')

    def test_plan_removal_restores_period_price(self):
        order = self._set_plan(self._new_order(), self.plan_yearly)
        self._set_plan(order, self.env['sale.subscription.plan'])
        self.assertPrice(order.order_line, 100.0, 100.0)

    def test_new_order_in_form(self):
        form = Form(self.env['sale.order'])
        form.partner_id = self.partner
        form.plan_id = self.plan_yearly
        with form.order_line.new() as line:
            line.product_id = self.product
            self.assertEqual(line.price_unit, 1200.0)
        with form.order_line.new() as line:
            line.product_id = self.product
            line.subscription_period_price = 90.0
            self.assertEqual(line.price_unit, 1080.0)
        with form.order_line.new() as line:
            line.product_id = self.one_time
        order = form.save()
        self.assertPrice(order.order_line[0], 1200.0, 100.0, source='catalog')
        self.assertPrice(order.order_line[1], 1080.0, 90.0, source='manual')
        self.assertEqual(order.order_line[2].price_unit, 50.0)

    # --- Entered prices ---
    def test_manual_price_survives_everything_but_pricelist(self):
        order = self._new_order()
        line = self._edit_line(order, subscription_period_price=80.0)
        self.assertPrice(line, 80.0, 80.0, source='manual')
        self._set_plan(order, self.plan_yearly)
        self.assertPrice(line, 960.0, 80.0, source='manual')
        self._edit_line(order, product_uom_qty=5)
        self.assertPrice(line, 960.0, 80.0, source='manual')
        self.product.list_price = 500.0
        self._set_plan(order, self.plan_quarterly)
        self.assertPrice(line, 240.0, 80.0, source='manual')

    def test_price_and_quantity_edited_together(self):
        order = self._new_order(self.plan_yearly)
        line = self._edit_line(order, subscription_period_price=80.0, product_uom_qty=5)
        self.assertPrice(line, 960.0, 80.0, source='manual')
        order.write({'order_line': [Command.update(line.id, {
            'subscription_period_price': 70.0, 'product_uom_qty': 7})]})
        self.assertPrice(line, 840.0, 70.0, source='manual')

    def test_basis_change(self):
        order = self._new_order(self.plan_yearly)
        line = self._edit_line(
            order, subscription_period_price=1000.0, subscription_price_basis='yearly')
        self.assertPrice(line, 1000.0, 1000.0, 'yearly', 'manual')
        self._set_plan(order, self.plan_quarterly)
        self.assertPrice(line, 250.0, 1000.0, 'yearly')

    def test_basis_change_without_plan(self):
        order = self._new_order()
        line = self._edit_line(order, subscription_price_basis='yearly')
        self.assertPrice(line, 100.0, 100.0, 'yearly', 'manual')
        self._set_plan(order, self.plan_yearly)
        self.assertPrice(line, 100.0, 100.0, 'yearly')

    def test_yearly_product(self):
        self.product.write({'list_price': 1000.0, 'subscription_price_basis': 'yearly'})
        order = self._new_order(self.plan_monthly)
        self.assertPrice(order.order_line, 83.33, 1000.0, 'yearly', 'catalog')
        self._set_plan(order, self.plan_yearly)
        self.assertPrice(order.order_line, 1000.0, 1000.0, 'yearly', 'catalog')

    # --- Server side ---
    def test_plan_written_from_code(self):
        order = self._new_order()
        order.plan_id = self.plan_yearly
        self.assertPrice(order.order_line, 1200.0, 100.0)
        order.write({'plan_id': self.plan_yearly.id})
        self.assertPrice(order.order_line, 1200.0, 100.0)
        order.write({'plan_id': self.plan_monthly.id})
        self.assertPrice(order.order_line, 100.0, 100.0)

    def test_unit_price_given_by_code_is_kept(self):
        """Other modules create lines with a final unit price."""
        order = self._new_order(self.plan_yearly, price_unit=1000.0)
        line = order.order_line
        self.assertPrice(line, 1000.0, 83.33, source='manual')
        line.product_uom_qty = 3
        order.action_confirm()
        self.assertEqual(line.price_unit, 1000.0)
        line.price_unit = 1200.0
        self.assertPrice(line, 1200.0, 100.0, source='manual')

    def test_copy(self):
        order = self._new_order(self.plan_yearly, subscription_period_price=80.0)
        self.assertPrice(order.copy().order_line, 960.0, 80.0, source='manual')

    def test_confirmed_order_is_not_repriced(self):
        order = self._new_order(self.plan_yearly)
        order.action_confirm()
        self.product.list_price = 500.0
        order.order_line.product_uom_qty = 4
        order.plan_id = self.plan_monthly
        self.assertPrice(order.order_line, 1200.0, 100.0)

    def test_locked_order_accepts_new_line(self):
        order = self._new_order(self.plan_yearly)
        order.action_confirm()
        order.locked = True
        line = self.env['sale.order.line'].create({
            'order_id': order.id, 'product_id': self.product.id})
        self.assertPrice(line, 1200.0, 100.0, source='catalog')

    # --- Prices defined per plan in Odoo ---
    def test_plan_price_is_not_converted(self):
        pricelist = self._add_plan_price(self.plan_yearly, 1000.0)
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'pricelist_id': pricelist.id,
            'order_line': [Command.create({'product_id': self.product.id})]})
        line = order.order_line
        self.assertPrice(line, 100.0, 100.0, source='catalog')
        self._set_plan(order, self.plan_yearly)
        self.assertPrice(line, 1000.0, 83.33, source='plan')
        self._edit_line(order, name='Edited')
        self.assertPrice(line, 1000.0, 83.33, source='plan')
        order.plan_id = self.plan_quarterly
        self.assertPrice(line, 300.0, 100.0, source='catalog')
        order.plan_id = self.plan_yearly
        self.assertPrice(line, 1000.0, 83.33, source='plan')

    def test_pricelist_change_replaces_manual_price(self):
        order = self._new_order(self.plan_yearly, subscription_period_price=80.0)
        pricelist = self._add_plan_price(self.plan_yearly, 1000.0)
        with Form(order) as form:
            form.pricelist_id = pricelist
        self.assertPrice(order.order_line, 1000.0, 83.33, source='plan')

    # --- Out of scope lines ---
    def test_weekly_plan_leaves_price_unchanged(self):
        order = self._new_order(subscription_period_price=80.0)
        self._set_plan(order, self.plan_weekly)
        self.assertEqual(order.order_line.price_unit, 80.0)
        self.assertFalse(order.order_line.is_subscription_period_priced)

    def test_one_time_line_untouched(self):
        order = self._new_order()
        order.order_line = [Command.create({'product_id': self.one_time.id, 'price_unit': 55.0})]
        line = order.order_line.filtered(lambda l: l.product_id == self.one_time)
        order.plan_id = self.plan_yearly
        self.assertEqual(line.price_unit, 55.0)
        self.assertFalse(line.subscription_price_source)

    # --- Existing data ---
    def test_existing_prices_are_kept(self):
        order = self._new_order(self.plan_yearly, price_unit=1000.0)
        line = order.order_line
        self.env.flush_all()
        self.env.cr.execute("""
            UPDATE sale_order_line SET subscription_price_source = NULL,
                   subscription_price_basis = NULL, subscription_period_price = NULL
             WHERE id = %s""", [line.id])
        self.env.invalidate_all()
        init_period_prices(self.env)
        self.assertPrice(line, 1000.0, 83.33, source='manual')
        self._set_plan(order, self.plan_monthly)
        self._set_plan(order, self.plan_yearly)
        self.assertEqual(line.price_unit, 1000.0)
