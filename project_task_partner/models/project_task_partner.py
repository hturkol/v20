# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import fields, models


class ProjectTaskPartner(models.Model):
    _name = 'project.task.partner'
    _description = 'Project Task Partner'
    _order = 'id'

    task_id = fields.Many2one(
        'project.task', string='Task', required=True,
        ondelete='cascade', index=True)
    partner_id = fields.Many2one(
        'res.partner', string='Partner', required=True, index=True)

    _sql_constraints = [
        ('task_partner_uniq', 'unique(task_id, partner_id)',
         'This partner is already listed on the task.'),
    ]

    def action_view_partner_tasks(self):
        self.ensure_one()
        return self.partner_id.action_view_tasks()
