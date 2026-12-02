# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_linked_company = fields.Boolean(
        'Independent Company', copy=False, index=True, tracking=True,
        help='A linked company keeps its own commercial entity under a parent '
             'company: its Tax ID, receivable/payable accounts, payment terms and '
             'journal entries are never synchronized with the parent. Standard '
             'smart buttons on the parent still aggregate its documents '
             '(child_of hierarchy).')
    linked_company_count = fields.Integer(
        '# Linked Companies', compute='_compute_linked_company_count', compute_sudo=True)
    linked_project_count = fields.Integer(
        '# Linked Projects', compute='_compute_linked_project_count', compute_sudo=True)
    group_company_id = fields.Many2one(
        'res.partner', 'Group Company', compute='_compute_group_company_id',
        store=True, recursive=True, index=True,
        help='Top-level company of the partner hierarchy (the partner itself when '
             'it has no parent), for consolidated reporting.')

    @api.depends('parent_id.group_company_id')
    def _compute_group_company_id(self):
        for partner in self:
            partner.group_company_id = partner.parent_id.group_company_id or partner

    @api.depends('child_ids.is_linked_company')
    def _compute_linked_company_count(self):
        for partner in self:
            partner.linked_company_count = len(
                partner.child_ids.filtered('is_linked_company'))

    @api.depends('child_ids')
    def _compute_linked_project_count(self):
        Project = self.env['project.project']
        for partner in self:
            partner.linked_project_count = Project.search_count(
                [('partner_id', 'child_of', partner.id)])

    # --- Commercial entity ---
    # In v20, every partner with a parent_id takes the parent's commercial
    # entity. For linked companies we restore the pre-v20 rule: a flagged
    # child is its own commercial entity and always counts as a company. The
    # core then skips it in the downward commercial sync (it only syncs
    # non-company children), does not prefix its display name with the
    # parent, and keeps its journal entries on itself. Its own contacts still
    # sync commercial fields up to it as usual.

    @api.depends('parent_id.commercial_partner_id', 'parent_id', 'is_linked_company')
    def _compute_commercial_partner(self):
        for partner in self:
            if not partner.parent_id or partner.is_linked_company:
                partner.commercial_partner_id = partner
            else:
                partner.commercial_partner_id = partner.parent_id.commercial_partner_id

    @api.depends('has_vat', 'commercial_partner_id', 'is_linked_company')
    def _compute_is_company(self):
        super()._compute_is_company()
        for partner in self:
            if partner.is_linked_company and partner.commercial_partner_id == partner:
                partner.is_company = True

    @api.constrains('is_linked_company', 'type')
    def _check_linked_company_type(self):
        # an 'other' address is exempt from address sync in both directions;
        # a 'contact' would take (and push back) the parent's address
        if self.filtered(lambda partner: partner.is_linked_company and partner.type != 'other'):
            raise ValidationError(_(
                'An independent company must use the "Other" address type, '
                'so that it keeps an address of its own.'))

    @api.onchange('parent_id')
    def onchange_parent_id(self):
        if self.is_linked_company:
            # keep the company's own address in the form
            return {}
        return super().onchange_parent_id()

    @api.onchange('is_linked_company')
    def _onchange_is_linked_company(self):
        # 'contact' children inherit the parent's address and cannot edit their
        # own; 'other' is exempt from address sync, so a linked company gets an
        # editable address block
        self.type = 'other' if self.is_linked_company else 'contact'

    @api.onchange('type')
    def _onchange_type_linked_company(self):
        # address types (invoice/delivery/other address kinds) cannot carry an
        # independent commercial identity
        if self.type not in ('contact', 'other'):
            self.is_linked_company = False

    # --- Writing ---
    def _check_linked_company_manager(self):
        """Independent companies bypass the accounting same-Tax-ID guard, so
        only accounting managers may flag them or move them between groups."""
        if not self.env.su and not self.env.user.has_group('account.group_account_manager'):
            raise AccessError(_(
                'Only accounting administrators can mark a partner as an independent '
                'company or link an independent company under a group company.'))

    @api.model_create_multi
    def create(self, vals_list):
        if any(vals.get('is_linked_company') for vals in vals_list):
            self._check_linked_company_manager()
        for vals in vals_list:
            if vals.get('is_linked_company') and vals.get('type', 'contact') == 'contact':
                vals['type'] = 'other'
        return super().create(vals_list)

    def write(self, vals):
        if 'is_linked_company' in vals and any(
                partner.is_linked_company != bool(vals['is_linked_company']) for partner in self):
            self._check_linked_company_manager()
        if 'is_linked_company' in vals and not vals['is_linked_company']:
            still_linked = self.filtered(
                lambda partner: partner.is_linked_company
                and vals.get('parent_id', partner.parent_id.id))
            if still_linked:
                parents = self.env['res.partner'].browse(
                    {vals.get('parent_id') or p.parent_id.id for p in still_linked})
                raise ValidationError(_(
                    'The "Independent Company" flag cannot be removed while the partner '
                    'is still linked to %(parents)s. Remove the parent company first.',
                    parents=', '.join(parents.mapped('name'))))
        if vals.get('is_linked_company'):
            self.filtered(lambda partner: not partner.is_linked_company)._check_no_shared_history()
        if vals.get('is_linked_company') and vals.get('type', 'contact') == 'contact':
            if 'type' in vals:
                vals = dict(vals, type='other')
            elif contacts := self.filtered(lambda partner: partner.type == 'contact'):
                # switch to an address of their own before the flag lands, so
                # the parent's address is neither pulled in nor pushed back
                super(ResPartner, contacts).write({'type': 'other'})
        if not vals.get('parent_id'):
            return super().write(vals)

        # The account module blocks setting a parent on partners that have
        # journal items with a different Tax ID, then repartners those items
        # to the commercial entity. Both are address-contact semantics; a
        # linked company keeps its history, so it takes the bypassed path.
        linked = self.filtered(
            lambda partner: partner.is_linked_company or vals.get('is_linked_company'))
        regular = self - linked
        res = super(ResPartner, regular).write(vals) if regular else True
        if linked:
            own_vals = {key: value for key, value in vals.items() if key != 'parent_id'}
            if own_vals:
                super(ResPartner, linked).write(own_vals)
            linked._set_group_parent(vals['parent_id'])
        return res

    def _check_no_shared_history(self):
        """A child contact's journal entries are booked on its parent's
        commercial entity, and account.move does not recompute that when the
        contact becomes its own entity. Flagging it would split its history:
        old entries stay on the parent, new ones go to the contact."""
        Move = self.env['account.move'].sudo()
        for partner in self:
            commercial = partner.commercial_partner_id
            if commercial == partner:
                continue
            if Move.search_count([
                ('partner_id', 'child_of', partner.id),
                ('commercial_partner_id', '=', commercial.id),
                ('state', '!=', 'cancel'),
            ], limit=1):
                raise UserError(_(
                    '%(partner)s already has journal entries recorded under %(commercial)s. '
                    'Making it an independent company would split its accounting history '
                    'between the two. Create a separate partner for the independent '
                    'company instead.',
                    partner=partner.display_name, commercial=commercial.display_name))

    def _set_group_parent(self, parent_id):
        """Set ``parent_id`` on linked companies, bypassing the account
        same-VAT guard via the low-level ``_write``. The record is its own
        commercial entity with an 'other' address, so nothing in
        ``_fields_sync`` applies. ``_write`` skips the checks done by
        ``write``, so access rights and constraints are enforced here."""
        self.check_access('write')
        self.check_field_access(self._fields['parent_id'], 'write')
        parent = self.env['res.partner'].browse(parent_id).exists()
        if not parent:
            raise ValidationError(_('The selected parent company does not exist.'))
        moved = self.filtered(lambda partner: partner.parent_id != parent)
        if moved:
            moved._check_linked_company_manager()
        for partner in moved:
            # _write() skips modified(); mirror write() so dependents on the
            # parent chain (stored related group_company_id, commercial
            # partner, parent_path...) get invalidated and recomputed
            partner.modified(['parent_id'], before=True)
            partner._write({'parent_id': parent.id})
            partner.invalidate_recordset(['parent_id'])
            partner.modified(['parent_id'])
            partner._message_log(body=_(
                'Linked under the group company %(parent)s.', parent=parent.display_name))
        if moved:
            moved._validate_fields(['parent_id'])
            moved._check_company(['parent_id'])

    # --- Actions ---
    def action_view_linked_projects(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Projects'),
            'res_model': 'project.project',
            'view_mode': 'kanban,list,form',
            'domain': [('partner_id', 'child_of', self.id)],
        }

    def action_view_linked_companies(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Linked Companies'),
            'res_model': 'res.partner',
            'view_mode': 'list,form',
            'domain': [('id', 'child_of', self.id), ('is_linked_company', '=', True)],
            'context': {
                'default_parent_id': self.id,
                'default_is_linked_company': True,
            },
        }
