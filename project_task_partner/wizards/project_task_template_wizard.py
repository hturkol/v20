# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import _, fields, models
from odoo.exceptions import UserError


class ProjectTaskTemplateWizard(models.TransientModel):
    _name = 'project.task.template.wizard'
    _description = 'Create Tasks from Template'

    task_ids = fields.Many2many(
        'project.task', string='Parent Tasks', required=True, readonly=True)
    template_id = fields.Many2one(
        'project.task', string='Template', required=True,
        domain="[('is_template', '=', True)]",
        help='The template and all its sub-tasks are copied under each '
             'parent task, keeping their original names.')

    def action_create(self):
        self.ensure_one()
        template = self.template_id
        created = self.env['project.task']
        for parent in self.task_ids:
            if not parent.project_id:
                raise UserError(_(
                    'Cannot create a task under "%(name)s": '
                    'the task has no project.',
                    name=parent.name))
            new_task_id = template.action_create_from_template({
                'parent_id': parent.id,
                'project_id': parent.project_id.id,
            })
            new_task = self.env['project.task'].browse(new_task_id)
            created |= new_task
            parent.message_post(
                body=_('Task created from template "%s": %s',
                       template.name, new_task.name),
                message_type='comment')
        if len(created) == 1:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'project.task',
                'res_id': created.id,
                'view_mode': 'form',
                'target': 'current',
            }
        return {
            'type': 'ir.actions.act_window',
            'name': _('Created Tasks'),
            'res_model': 'project.task',
            'domain': [('id', 'in', created.ids)],
            'view_mode': 'list,form',
            'target': 'current',
        }
