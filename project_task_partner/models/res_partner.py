# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.
from odoo import _, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _compute_task_count(self):
        super()._compute_task_count()
        all_partners = self.with_context(active_test=False).search_fetch(
            [('id', 'child_of', self.ids)], ['parent_id'])
        self_ids = set(self._ids)

        # in multi mode partner_id is ignored: the Partners tab lines are
        # the partners, so drop the partner_id-based count for those tasks
        multi_data = self.env['project.task']._read_group(
            domain=[
                ('partner_id', 'in', all_partners.ids),
                ('is_multi_partner', '=', True),
            ],
            groupby=['partner_id'], aggregates=['__count'],
        )
        for partner, count in multi_data:
            while partner:
                if partner.id in self_ids:
                    partner.task_count -= count
                partner = partner.parent_id

        # add tasks where this partner (or one of its children) is listed
        # as an additional partner on a multi-partner task
        line_data = self.env['project.task.partner']._read_group(
            domain=[
                ('partner_id', 'in', all_partners.ids),
                ('task_id.is_multi_partner', '=', True),
            ],
            groupby=['partner_id'], aggregates=['__count'],
        )
        for partner, count in line_data:
            while partner:
                if partner.id in self_ids:
                    partner.task_count += count
                partner = partner.parent_id

    def _get_task_domain(self):
        self.ensure_one()
        all_child = self.with_context(active_test=False).search(
            [('id', 'child_of', self.ids)])
        partner_ids = (self | all_child).ids
        return [
            '|',
                '&',
                    ('is_multi_partner', '=', False),
                    ('partner_id', 'in', partner_ids),
                '&',
                    ('is_multi_partner', '=', True),
                    ('partner_line_ids.partner_id', 'in', partner_ids),
        ]

    def action_view_tasks(self):
        self.ensure_one()
        action = {
            **self.env["ir.actions.actions"]._for_xml_id(
                "project.project_task_action_from_partner"),
            'display_name': _("%(partner_name)s's Tasks", partner_name=self.name),
            'context': {
                'default_partner_id': self.id,
            },
        }
        search_domain = self._get_task_domain()
        if self.task_count <= 1:
            task = self.env['project.task'].search(search_domain, limit=1)
            action['res_id'] = task.id
            action['views'] = [
                (view_id, view_type)
                for view_id, view_type in action['views']
                if view_type == "form"
            ]
        else:
            action['domain'] = search_domain
        return action
