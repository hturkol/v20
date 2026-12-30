# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import _, api, fields, models
from odoo.exceptions import UserError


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
        parent_id = res.get('parent_id') or self.env.context.get('default_parent_id')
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
        tasks = super().create(vals_list)
        tasks._propagate_partners_to_parent()
        return tasks

    def write(self, vals):
        res = super().write(vals)
        if {'partner_id', 'multi_partner_ids', 'parent_id'} & vals.keys():
            self._propagate_partners_to_parent()
        return res

    def _propagate_partners_to_parent(self):
        """Roll sub-task partners up into the Partners tab of every
        multi-partner ancestor of the task."""
        for task in self:
            partners = task.partner_id | task.multi_partner_ids
            if not partners:
                continue
            ancestor = task.parent_id
            while ancestor:
                if ancestor.is_multi_partner:
                    missing = partners - ancestor.multi_partner_ids
                    if missing:
                        ancestor.sudo().write({'multi_partner_ids': [
                            (4, partner_id) for partner_id in missing.ids
                        ]})
                ancestor = ancestor.parent_id

    @api.onchange('is_multi_partner')
    def _onchange_is_multi_partner(self):
        # partner_id is hidden in multi mode, so carry it over into the
        # Partners tab instead of losing the selection
        if (self.is_multi_partner and self.partner_id
                and self.partner_id not in self.multi_partner_ids):
            self.multi_partner_ids = [(4, self.partner_id.id)]

    def action_create_partner_subtasks(self):
        """Create one sub-task per partner in the Partners tab.

        Each sub-task gets the parent's name and the partner in its own
        Customer field, lands on the project's first stage, and partners
        that already have a sub-task under this task are skipped — so the
        action is safe to run repeatedly. Partners that have a sub-task
        are removed from this task's Partners tab.
        """
        Task = self.env['project.task']
        created = Task
        processed = False
        for task in self:
            if not task.is_multi_partner or not task.multi_partner_ids:
                continue
            processed = True
            if not task.project_id:
                raise UserError(_(
                    'Cannot create sub-tasks for "%(name)s": the task has no project.',
                    name=task.name))
            existing = task.child_ids.partner_id | task.child_ids.multi_partner_ids
            missing = task.multi_partner_ids - existing
            if missing:
                new_tasks = Task.create([{
                    'name': task.name,
                    'parent_id': task.id,
                    'project_id': task.project_id.id,
                    'partner_id': partner.id,
                    'stage_id': task.project_id._get_default_task_stage().id,
                } for partner in missing])
                created |= new_tasks
                task.message_post(
                    body=_('Partner sub-tasks created for: %s',
                           ', '.join(missing.mapped('display_name'))),
                    message_type='comment')
            task.write({'multi_partner_ids': [
                (3, partner.id) for partner in task.multi_partner_ids]})
        if not processed:
            raise UserError(_(
                'No partner sub-tasks were created. Enable Multi Partner '
                'and select partners on the task first.'))
        return created
