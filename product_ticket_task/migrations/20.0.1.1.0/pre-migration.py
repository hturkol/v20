# SPDX-License-Identifier: LicenseRef-Projet-Proprietary
#
# Copyright (c) 2026 Projet İş Çözümleri Limited Şirketi
#
# This file is part of a proprietary Odoo addon.
# Use of this file is governed by the LICENSE file included
# in the root of this repository.


def migrate(cr, version):
    """Carry project.task.product_tmpl_id (many2one) over into the new
    product_tmpl_ids (many2many) relation table.

    Runs before the schema update, while the old column still exists.
    """
    cr.execute("""
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'project_task'
          AND column_name = 'product_tmpl_id'
    """)
    if not cr.fetchone():
        return
    cr.execute("""
        CREATE TABLE IF NOT EXISTS project_task_product_tmpl_rel (
            task_id INTEGER NOT NULL,
            product_tmpl_id INTEGER NOT NULL
        )
    """)
    cr.execute("""
        INSERT INTO project_task_product_tmpl_rel (task_id, product_tmpl_id)
        SELECT id, product_tmpl_id FROM project_task
        WHERE product_tmpl_id IS NOT NULL
    """)
    cr.execute("""
        CREATE INDEX IF NOT EXISTS project_task_product_tmpl_rel_task_id
        ON project_task_product_tmpl_rel (task_id)
    """)
    cr.execute("""
        CREATE INDEX IF NOT EXISTS project_task_product_tmpl_rel_product_tmpl_id
        ON project_task_product_tmpl_rel (product_tmpl_id)
    """)
