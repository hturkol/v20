# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2025 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.

from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tools import float_is_zero
from odoo.tools.misc import format_amount


class MtrVesselQuotationWizard(models.TransientModel):
    _name = 'mtr.vessel.quotation.wizard'
    _description = 'Create Vessel Quotations Wizard'

    master_order_id = fields.Many2one('sale.order', 'Master Quotation', required=True, readonly=True)
    partner_id = fields.Many2one(related='master_order_id.partner_id', string='Management Company')
    currency_id = fields.Many2one(related='master_order_id.currency_id')
    line_ids = fields.One2many('mtr.vessel.quotation.wizard.line', 'wizard_id', 'Vessels')
    alloc_ids = fields.One2many('mtr.vessel.quotation.wizard.alloc', 'wizard_id', 'Allocation')
    distribution_warning = fields.Html(
        'Allocation Differences', compute='_compute_distribution_warning', readonly=True)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        master = self.env['sale.order'].browse(
            self.env.context.get('default_master_order_id')
            or self.env.context.get('active_id'))
        if not master.exists():
            return res
        commercial = master.partner_id.commercial_partner_id
        vessels = self.env['res.partner'].search([('is_vessel', '=', True)])
        # Vessels linked to the master partner (via management company or their
        # legal entity / parent) are pre-selected; all other vessels are still
        # listed so the user can include them with a single click.
        matched_ids = {
            vessel.id for vessel in vessels
            if commercial.id in (
                vessel.vessel_management_id | vessel.parent_id
            ).commercial_partner_id.ids
        }
        existing = {
            order.vessel_id.id: order.id
            for order in master.vessel_order_ids
            if order.vessel_id
        }
        new_vessels = vessels.filtered(
            lambda vessel: vessel.id in matched_ids and vessel.id not in existing)
        if 'line_ids' in fields_list:
            ordered = vessels.sorted(
                key=lambda v: (v.id not in matched_ids, v.name or ''))
            res['line_ids'] = [
                Command.create({
                    'vessel_id': vessel.id,
                    'sale_order_id': existing.get(vessel.id),
                    'selected': vessel.id in matched_ids and vessel.id not in existing,
                })
                for vessel in ordered
            ]
        if 'alloc_ids' in fields_list and new_vessels:
            res['alloc_ids'] = [
                Command.create(alloc_vals)
                for alloc_vals in master._get_vessel_allocation_suggestions(new_vessels)
            ]
        return res

    @api.depends('line_ids.selected', 'alloc_ids.order_line_id', 'alloc_ids.amount')
    def _compute_distribution_warning(self):
        for wizard in self:
            if not wizard.master_order_id or not wizard.currency_id:
                wizard.distribution_warning = False
                continue
            selected_vessels = wizard.line_ids.filtered('selected').vessel_id
            items = []
            for line in wizard.master_order_id.order_line:
                if line.display_type or line.is_downpayment:
                    continue
                allocated = line.allocated_amount + sum(
                    wizard.alloc_ids.filtered(
                        lambda alloc: alloc.order_line_id == line
                        and alloc.vessel_id in selected_vessels).mapped('amount'))
                difference = line.price_subtotal - allocated
                if not float_is_zero(difference, precision_rounding=wizard.currency_id.rounding):
                    items.append('<li>%s: %s / %s (%s %s)</li>' % (
                        line.name.split('\n')[0],
                        format_amount(self.env, allocated, wizard.currency_id),
                        format_amount(self.env, line.price_subtotal, wizard.currency_id),
                        _('difference:'),
                        format_amount(self.env, difference, wizard.currency_id),
                    ))
            if items:
                wizard.distribution_warning = (
                    '<div class="alert alert-warning" role="alert">'
                    '<strong>%s</strong><ul class="mb-0">%s</ul></div>'
                ) % (_('Allocated amounts differ from the master line totals:'), ''.join(items))
            else:
                wizard.distribution_warning = False

    def _set_allocation_amount(self, vessel, order_line, amount):
        alloc = self.alloc_ids.filtered(
            lambda a: a.vessel_id == vessel and a.order_line_id == order_line)
        if alloc:
            alloc.amount = amount
        else:
            self.alloc_ids = [Command.create({
                'vessel_id': vessel.id,
                'order_line_id': order_line.id,
                'amount': amount,
            })]

    def _reopen_action(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def _get_selected_vessels(self):
        selected = self.line_ids.filtered(
            lambda line: line.selected and line.vessel_id).vessel_id
        if not selected:
            raise UserError(_('Please select at least one vessel.'))
        return selected

    def _remove_allocations_for_unselected(self):
        """Drop allocation rows of vessels that are not selected — they are
        only suggestions and must not influence totals or stay visible in
        the Allocation tab."""
        selected = self.line_ids.filtered('selected').vessel_id
        stale = self.alloc_ids.filtered(
            lambda alloc: alloc.vessel_id not in selected)
        if stale:
            self.alloc_ids = self.alloc_ids - stale

    def action_redistribute_equal(self):
        """Split each master line's remaining amount equally over the selected
        vessels. Existing allocation values for those vessels are overwritten,
        so this is a 'reset to equal shares' action the user can tweak after."""
        self.ensure_one()
        self._remove_allocations_for_unselected()
        selected = self._get_selected_vessels()
        count = len(selected)
        for line in self.master_order_id.order_line:
            if line.display_type or line.is_downpayment:
                continue
            remaining = max(0.0, line.price_subtotal - line.allocated_amount)
            share = self.currency_id.round(remaining / count)
            distributed = 0.0
            for index, vessel in enumerate(selected):
                if index == count - 1:
                    amount = self.currency_id.round(remaining - distributed)
                else:
                    amount = share
                    distributed = self.currency_id.round(distributed + amount)
                self._set_allocation_amount(vessel, line, max(0.0, amount))
        return self._reopen_action()

    def action_apply_total_to_each(self):
        """Assign each selected vessel the FULL master line total — the master
        amount is not split, it is applied per vessel (allocated total will
        exceed the master total; the warning banner shows the difference)."""
        self.ensure_one()
        self._remove_allocations_for_unselected()
        selected = self._get_selected_vessels()
        for line in self.master_order_id.order_line:
            if line.display_type or line.is_downpayment:
                continue
            for vessel in selected:
                self._set_allocation_amount(vessel, line, line.price_subtotal)
        return self._reopen_action()

    def action_create_quotations(self):
        self.ensure_one()
        master = self.master_order_id
        lines = self.line_ids.filtered(lambda line: line.selected and not line.sale_order_id)
        if not lines:
            raise UserError(_('Please select at least one vessel without an existing quotation.'))
        # Selected vessels without any allocation rows (e.g. added manually to
        # the list) get automatic suggestions based on the remaining amounts.
        fallback_vessels = lines.vessel_id.filtered(
            lambda vessel: vessel not in self.alloc_ids.vessel_id)
        fallback = {
            (suggestion['vessel_id'], suggestion['order_line_id']): suggestion['amount']
            for suggestion in master._get_vessel_allocation_suggestions(fallback_vessels)
        }
        orders = self.env['sale.order']
        for line in lines:
            allocations = {
                alloc.order_line_id.id: alloc.amount
                for alloc in self.alloc_ids
                if alloc.vessel_id == line.vessel_id
            }
            for (vessel_id, order_line_id), amount in fallback.items():
                if vessel_id == line.vessel_id.id:
                    allocations.setdefault(order_line_id, amount)
            order = master._create_vessel_order(line.vessel_id, allocations=allocations)
            orders |= order
            line.sale_order_id = order
        if self.distribution_warning:
            master.message_post(
                body=Markup('<p>%s</p>%s') % (
                    _('Vessel quotations %s created.', ', '.join(orders.mapped('name'))),
                    Markup(self.distribution_warning)),
                message_type='notification')
        else:
            master.message_post(
                body=_('Vessel quotations created: %s', ', '.join(orders.mapped('name'))),
                message_type='notification')
        return orders._get_records_action(name=_('Vessel Quotations'))


class MtrVesselQuotationWizardLine(models.TransientModel):
    _name = 'mtr.vessel.quotation.wizard.line'
    _description = 'Vessel Quotation Wizard Line'

    wizard_id = fields.Many2one('mtr.vessel.quotation.wizard', required=True, ondelete='cascade')
    selected = fields.Boolean('Create', default=True)
    vessel_id = fields.Many2one(
        'res.partner', 'Vessel', required=True, domain="[('is_vessel', '=', True)]")
    partner_id = fields.Many2one(
        related='vessel_id.parent_id', string='Legal Entity')
    imo_number = fields.Char(related='vessel_id.imo_number', string='IMO Number')
    sale_order_id = fields.Many2one('sale.order', 'Existing Quotation', readonly=True)
    allocated_total = fields.Monetary(
        'Allocated Total', compute='_compute_allocated_total',
        currency_field='currency_id', readonly=True)
    currency_id = fields.Many2one(related='wizard_id.currency_id')

    @api.depends('wizard_id.alloc_ids.vessel_id', 'wizard_id.alloc_ids.amount')
    def _compute_allocated_total(self):
        for line in self:
            line.allocated_total = sum(
                line.wizard_id.alloc_ids.filtered(
                    lambda alloc: alloc.vessel_id == line.vessel_id).mapped('amount'))

    @api.onchange('vessel_id')
    def _onchange_vessel_id(self):
        existing = {
            order.vessel_id.id: order.id
            for order in self.wizard_id.master_order_id.vessel_order_ids
            if order.vessel_id
        }
        self.sale_order_id = existing.get(self.vessel_id.id)
        self.selected = not self.sale_order_id
        self._suggest_allocations_for_vessel()

    @api.onchange('selected')
    def _onchange_selected(self):
        # 'selected' is the user's own choice and must never be forced back.
        if not self.selected:
            # Allocation rows only make sense for selected vessels — drop
            # this vessel's suggestions so the Allocation tab reflects the
            # current selection. They are regenerated if it is re-selected.
            self.wizard_id.alloc_ids = self.wizard_id.alloc_ids.filtered(
                lambda alloc: alloc.vessel_id != self.vessel_id)
            return
        # A vessel that already has a quotation under this master cannot be
        # picked again — a second order cannot be created for it anyway.
        if self.sale_order_id:
            self.selected = False
            return {'warning': {
                'title': _('Vessel already quoted'),
                'message': _(
                    'A quotation already exists for %(vessel)s under this master quotation.',
                    vessel=self.vessel_id.display_name),
            }}
        self._suggest_allocations_for_vessel()

    def _suggest_allocations_for_vessel(self):
        """When a vessel is picked manually on the list, suggest allocation rows
        for it (equal share of each line's remaining amount over the currently
        selected vessels). Suggestions are editable in the Allocation tab."""
        wizard = self.wizard_id
        vessel = self.vessel_id
        if not wizard or not wizard.master_order_id or not vessel or not self.selected:
            return
        if vessel in wizard.alloc_ids.vessel_id:
            return
        count = len(wizard.line_ids.filtered(
            lambda line: line.selected and line.vessel_id)) or 1
        for line in wizard.master_order_id.order_line:
            if line.display_type or line.is_downpayment:
                continue
            remaining = max(0.0, line.price_subtotal - line.allocated_amount)
            wizard.alloc_ids |= self.env['mtr.vessel.quotation.wizard.alloc'].new({
                'vessel_id': vessel.id,
                'order_line_id': line.id,
                'amount': max(0.0, wizard.currency_id.round(remaining / count)),
            })

    @api.constrains('vessel_id')
    def _check_vessel_id(self):
        for line in self:
            others = line.wizard_id.line_ids - line
            if line.vessel_id and line.vessel_id in others.vessel_id:
                raise ValidationError(
                    _('Vessel %s is already in the list.', line.vessel_id.display_name))


class MtrVesselQuotationWizardAlloc(models.TransientModel):
    _name = 'mtr.vessel.quotation.wizard.alloc'
    _description = 'Vessel Quotation Allocation Line'

    wizard_id = fields.Many2one('mtr.vessel.quotation.wizard', required=True, ondelete='cascade')
    # NOTE: readonly values are skipped by the web client when saving o2m
    # records — the view must keep force_save="1" on vessel_id/order_line_id.
    vessel_id = fields.Many2one(
        'res.partner', 'Vessel', required=True, readonly=True,
        domain="[('is_vessel', '=', True)]")
    order_line_id = fields.Many2one(
        'sale.order.line', 'Master Line', required=True, readonly=True)
    product_id = fields.Many2one(related='order_line_id.product_id', string='Product')
    line_subtotal = fields.Monetary(
        related='order_line_id.price_subtotal', string='Master Total', readonly=True)
    currency_id = fields.Many2one(related='order_line_id.currency_id')
    amount = fields.Monetary('Allocated Amount', currency_field='currency_id')

    _vessel_line_uniq = models.Constraint(
        'UNIQUE(wizard_id, vessel_id, order_line_id)',
        'Each vessel can only have one allocation per product line.',
    )
