# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    ticket_count = fields.Integer(
        string='Tickets',
        compute='_compute_ticket_task_counts',
    )
    task_count = fields.Integer(
        string='Tasks',
        compute='_compute_ticket_task_counts',
    )

    def _compute_ticket_task_counts(self):
        tickets = self.env['helpdesk.ticket'].sudo()
        tasks = self.env['project.task'].sudo()
        for template in self:
            if not template._origin:
                template.ticket_count = 0
                template.task_count = 0
                continue
            template.ticket_count = tickets.search_count(
                [('product_tmpl_id', '=', template.id)])
            template.task_count = tasks.search_count(
                [('product_tmpl_ids', 'in', [template.id])])

    def action_view_tickets(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._('Tickets'),
            'res_model': 'helpdesk.ticket',
            'view_mode': 'kanban,list,form,pivot,graph',
            'domain': [('product_tmpl_id', '=', self.id)],
            'context': {'default_product_tmpl_id': self.id},
        }

    def action_view_tasks(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._('Tasks'),
            'res_model': 'project.task',
            'view_mode': 'kanban,list,form,calendar,pivot,graph,activity',
            'domain': [('product_tmpl_ids', 'in', self.ids)],
            'context': {'default_product_tmpl_ids': [(6, 0, self.ids)]},
        }
