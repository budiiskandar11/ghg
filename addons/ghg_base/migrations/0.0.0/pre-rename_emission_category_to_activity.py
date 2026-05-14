# -*- coding: utf-8 -*-
"""Rename persisted model key from ghg.emission.category to ghg.activity.category.

Needed when upgrading DBs that still have ir.model / ir.model.data / views
pointing at the old _name after the Python model was renamed.
"""


def migrate(cr, version):
    updates = [
        (
            """
            UPDATE ir_model_data
            SET model = 'ghg.activity.category'
            WHERE model = 'ghg.emission.category'
            """
        ),
        (
            """
            UPDATE ir_model
            SET model = 'ghg.activity.category'
            WHERE model = 'ghg.emission.category'
            """
        ),
        (
            """
            UPDATE ir_act_window
            SET res_model = 'ghg.activity.category'
            WHERE res_model = 'ghg.emission.category'
            """
        ),
        (
            """
            UPDATE ir_ui_view
            SET model = 'ghg.activity.category'
            WHERE model = 'ghg.emission.category'
            """
        ),
        (
            """
            UPDATE ir_act_report_xml
            SET model = 'ghg.activity.category'
            WHERE model = 'ghg.emission.category'
            """
        ),
    ]
    for query in updates:
        cr.execute(query)
