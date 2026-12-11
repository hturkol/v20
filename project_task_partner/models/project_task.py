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
    def _get_default_partner_id(self, project=None, parent=None):
        # a multi-partner parent ignores partner_id, so a sub-task should
        # not inherit it — the partner is chosen freely per sub-task
        if parent and parent.is_multi_partner:
            return False
        return super()._get_default_partner_id(project=project, parent=parent)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        # the Sub-tasks list passes 'default_partner_id' from the parent;
        # clear it when the parent is in multi-partner mode so the
        # sub-task starts with a free partner choice
        parent_id = res.get('parent_id') or self._context.get('default_parent_id')
        if parent_id and 'partner_id' in res:
            parent = self.env['project.task'].browse(parent_id)
            if parent.exists() and parent.is_multi_partner:
                res['partner_id'] = False
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # partner_id is ignored in multi mode, so carry it over as a
            # Partners tab entry unless partners were explicitly provided
            if (vals.get('is_multi_partner') and vals.get('partner_id')
                    and 'multi_partner_ids' not in vals):
                vals['multi_partner_ids'] = [(6, 0, [vals['partner_id']])]
        return super().create(vals_list)

    @api.onchange('is_multi_partner')
    def _onchange_is_multi_partner(self):
        # partner_id is hidden in multi mode, so carry it over into the
        # Partners tab instead of losing the selection
        if (self.is_multi_partner and self.partner_id
                and self.partner_id not in self.multi_partner_ids):
            self.multi_partner_ids = [(4, self.partner_id.id)]
