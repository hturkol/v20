# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestSubscriptionPeriodPricing(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'Test Customer'})
        cls.product = cls.env['product.product'].create({
            'name': 'Subscription Service',
            'type': 'service',
            'recurring_invoice': True,
            'list_price': 0.0,
        })
        cls.one_time = cls.env['product.product'].create({
            'name': 'One Time Service',
            'type': 'service',
            'recurring_invoice': False,
            'list_price': 0.0,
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

    def _new_order(self, price=100.0, product=None):
        return self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': (product or self.product).id,
                'product_uom_qty': 1,
                'price_unit': price,
            })],
        })

    def _set_plan(self, order, plan, apply=True):
        form = Form(order)
        form.plan_id = plan
        order = form.save()
        if apply:
            order.action_apply_subscription_period_pricing()
        return order

    def test_monthly_basis_yearly_plan_multiplies(self):
        order = self._new_order(price=100.0)
        order = self._set_plan(order, self.plan_yearly)
        self.assertEqual(order.order_line.price_unit, 1200.0)
        self.assertEqual(order.subscription_period_months, 12)

    def test_monthly_basis_quarterly_plan_multiplies(self):
        order = self._new_order(price=100.0)
        order = self._set_plan(order, self.plan_quarterly)
        self.assertEqual(order.order_line.price_unit, 300.0)

    def test_yearly_basis_monthly_plan_divides(self):
        order = self._new_order(price=1200.0)
        order.price_basis = 'yearly'
        order = self._set_plan(order, self.plan_monthly)
        self.assertEqual(order.order_line.price_unit, 100.0)

    def test_yearly_basis_yearly_plan_keeps_price(self):
        order = self._new_order(price=1200.0)
        order.price_basis = 'yearly'
        order = self._set_plan(order, self.plan_yearly)
        self.assertEqual(order.order_line.price_unit, 1200.0)

    def test_plan_removal_restores_base_price(self):
        order = self._new_order(price=100.0)
        order = self._set_plan(order, self.plan_yearly)
        self.assertEqual(order.order_line.price_unit, 1200.0)
        order = self._set_plan(order, False)
        self.assertEqual(order.order_line.price_unit, 100.0)
        self.assertEqual(order.subscription_period_months, 0)

    def test_plan_switch_back_to_monthly_divides(self):
        order = self._new_order(price=100.0)
        order = self._set_plan(order, self.plan_yearly)
        self.assertEqual(order.order_line.price_unit, 1200.0)
        order = self._set_plan(order, self.plan_monthly)
        self.assertEqual(order.order_line.price_unit, 100.0)

    def test_plan_switch_yearly_to_quarterly(self):
        order = self._new_order(price=100.0)
        order = self._set_plan(order, self.plan_yearly)
        order = self._set_plan(order, self.plan_quarterly)
        self.assertEqual(order.order_line.price_unit, 300.0)

    def test_repeated_plan_selection_does_not_compound(self):
        order = self._new_order(price=100.0)
        order = self._set_plan(order, self.plan_yearly)
        order = self._set_plan(order, self.plan_monthly)
        order = self._set_plan(order, self.plan_yearly)
        self.assertEqual(order.order_line.price_unit, 1200.0)

    def test_pending_state_requires_apply(self):
        order = self._new_order(price=100.0)
        order = self._set_plan(order, self.plan_yearly, apply=False)
        # Prices untouched until the user confirms via the button
        self.assertEqual(order.order_line.price_unit, 100.0)
        self.assertTrue(order.period_pricing_pending)
        order.action_apply_subscription_period_pricing()
        self.assertEqual(order.order_line.price_unit, 1200.0)
        self.assertFalse(order.period_pricing_pending)

    def test_confirm_applies_pending_pricing(self):
        order = self._new_order(price=100.0)
        order = self._set_plan(order, self.plan_yearly, apply=False)
        order.action_confirm()
        self.assertEqual(order.order_line.price_unit, 1200.0)

    def test_non_subscription_line_untouched(self):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [
                (0, 0, {'product_id': self.product.id, 'product_uom_qty': 1,
                        'price_unit': 100.0}),
                (0, 0, {'product_id': self.one_time.id, 'product_uom_qty': 1,
                        'price_unit': 50.0}),
            ],
        })
        order = self._set_plan(order, self.plan_yearly)
        sub_line = order.order_line.filtered(lambda l: l.product_id == self.product)
        other_line = order.order_line.filtered(lambda l: l.product_id == self.one_time)
        self.assertEqual(sub_line.price_unit, 1200.0)
        self.assertEqual(other_line.price_unit, 50.0)
