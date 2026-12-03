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
    multi_partner_ids = fields.Many2many(
        'res.partner', 'project_task_multi_partner_rel',
        'task_id', 'partner_id', string='Partners',
        help='Additional business partners on this task. Used instead of '
             'the Customer field when Multi Partner is enabled.')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        parent_id = res.get('parent_id') or self._context.get('default_parent_id')
        if parent_id:
            parent = self.env['project.task'].browse(parent_id)
            if parent.exists() and parent.is_multi_partner:
                res.setdefault('is_multi_partner', True)
                if 'multi_partner_ids' not in res:
                    res['multi_partner_ids'] = [
                        (6, 0, parent.multi_partner_ids.ids)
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
                    if 'multi_partner_ids' not in vals and parent.multi_partner_ids:
                        vals['multi_partner_ids'] = [
                            (6, 0, parent.multi_partner_ids.ids)
                        ]
            # partner_id is ignored in multi mode, so carry it over as a
            # Partners tab entry unless partners were explicitly provided
            # (e.g. inherited from a multi parent, where partner_id stays ignored)
            if (vals.get('is_multi_partner') and vals.get('partner_id')
                    and 'multi_partner_ids' not in vals):
                vals['multi_partner_ids'] = [(6, 0, [vals['partner_id']])]
        return super().create(vals_list)

    @api.onchange('parent_id')
    def _onchange_parent_id_partners(self):
        if (self.parent_id and self.parent_id.is_multi_partner
                and not self.multi_partner_ids):
            self.multi_partner_ids = [
                (6, 0, self.parent_id.multi_partner_ids.ids)
            ]
            self.is_multi_partner = True

    @api.onchange('is_multi_partner')
    def _onchange_is_multi_partner(self):
        # partner_id is hidden in multi mode, so carry it over into the
        # Partners tab instead of losing the selection
        if (self.is_multi_partner and self.partner_id
                and self.partner_id not in self.multi_partner_ids):
            self.multi_partner_ids = [(4, self.partner_id.id)]
