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
            if not parent_id:
                continue
            parent = self.env['project.task'].browse(parent_id)
            if not parent.exists() or not parent.is_multi_partner:
                continue
            vals.setdefault('is_multi_partner', True)
            if 'partner_line_ids' not in vals and parent.partner_line_ids:
                vals['partner_line_ids'] = [
                    (0, 0, {'partner_id': line.partner_id.id})
                    for line in parent.partner_line_ids
                ]
        return super().create(vals_list)

    @api.onchange('parent_id')
    def _onchange_parent_id_partners(self):
        if (self.parent_id and self.parent_id.is_multi_partner
                and not self.partner_line_ids):
            self.is_multi_partner = True
            self.partner_line_ids = [
                (0, 0, {'partner_id': partner_id})
                for partner_id in self.parent_id.partner_line_ids.partner_id.ids
            ]
