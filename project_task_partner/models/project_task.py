# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import api, fields, models


class ProjectTask(models.Model):
    _inherit = 'project.task'

    is_multi_partner = fields.Boolean(
        string='Multi Partner',
        help='Show the Partners tab to select multiple business partners '
             'on this task.')
    partner_line_ids = fields.One2many(
        'project.task.partner', 'task_id', string='Partners')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        parent_id = res.get('parent_id') or self._context.get('default_parent_id')
        if parent_id:
            parent = self.env['project.task'].browse(parent_id)
            if parent.exists() and parent.is_multi_partner:
                res.setdefault('is_multi_partner', True)
                if 'partner_line_ids' not in res:
                    res['partner_line_ids'] = [
                        (0, 0, {'partner_id': partner_id})
                        for partner_id in parent.partner_line_ids.partner_id.ids
                    ]
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            parent_id = vals.get('parent_id')
            if parent_id:
                parent = self.env['project.task'].browse(parent_id)
                if parent.exists() and parent.is_multi_partner:
                    vals.setdefault('is_multi_partner', True)
                    if 'partner_line_ids' not in vals and parent.partner_line_ids:
                        vals['partner_line_ids'] = [
                            (0, 0, {'partner_id': line.partner_id.id})
                            for line in parent.partner_line_ids
                        ]
            # partner_id is ignored in multi mode, so carry it over as a
            # Partners tab line unless lines were explicitly provided
            # (e.g. inherited from a multi parent, where partner_id stays ignored)
            if (vals.get('is_multi_partner') and vals.get('partner_id')
                    and 'partner_line_ids' not in vals):
                vals['partner_line_ids'] = [
                    (0, 0, {'partner_id': vals['partner_id']})
                ]
        return super().create(vals_list)

    @api.onchange('parent_id')
    def _onchange_parent_id_partners(self):
        if (self.parent_id and self.parent_id.is_multi_partner
                and not self.partner_line_ids):
            self.partner_line_ids = [
                (0, 0, {'partner_id': partner_id})
                for partner_id in self.parent_id.partner_line_ids.partner_id.ids
            ]
            self.is_multi_partner = True

    @api.onchange('is_multi_partner')
    def _onchange_is_multi_partner(self):
        # partner_id is hidden in multi mode, so carry it over as the first
        # line of the Partners tab instead of losing the selection
        if not self.is_multi_partner or not self.partner_id:
            return
        partner_ids = [self.partner_id.id] + [
            line.partner_id.id for line in self.partner_line_ids
            if line.partner_id.id != self.partner_id.id
        ]
        self.partner_line_ids = [
            (0, 0, {'partner_id': partner_id})
            for partner_id in partner_ids
        ]
