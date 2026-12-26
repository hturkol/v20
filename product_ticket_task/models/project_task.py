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

    product_tmpl_ids = fields.Many2many(
        'product.template', 'project_task_product_tmpl_rel',
        'task_id', 'product_tmpl_id',
        string='Products',
        tracking=True,
        help='Products this task relates to. Used to report tasks per product.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        # Tasks created from a helpdesk ticket (helpdesk_ticket_to_task module)
        # inherit the ticket's product so per-product reporting stays consistent.
        if 'helpdesk_ticket_id' in self._fields:
            Ticket = self.env['helpdesk.ticket']
            for vals in vals_list:
                ticket_id = vals.get('helpdesk_ticket_id')
                if isinstance(ticket_id, int) and 'product_tmpl_ids' not in vals:
                    product_tmpl_id = Ticket.browse(ticket_id).product_tmpl_id
                    if product_tmpl_id:
                        vals['product_tmpl_ids'] = [(6, 0, product_tmpl_id.ids)]
        return super().create(vals_list)
