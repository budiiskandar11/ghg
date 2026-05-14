# -*- coding: utf-8 -*-
"""Rename model key ghg.emission.faktor.line -> ghg.emission.factor.line in persisted metadata."""


def migrate(cr, version):
    queries = [
        """
        UPDATE ir_model_data
        SET model = 'ghg.emission.factor.line'
        WHERE model = 'ghg.emission.faktor.line'
        """,
        """
        UPDATE ir_model
        SET model = 'ghg.emission.factor.line'
        WHERE model = 'ghg.emission.faktor.line'
        """,
        """
        UPDATE ir_act_window
        SET res_model = 'ghg.emission.factor.line'
        WHERE res_model = 'ghg.emission.faktor.line'
        """,
        """
        UPDATE ir_ui_view
        SET model = 'ghg.emission.factor.line'
        WHERE model = 'ghg.emission.faktor.line'
        """,
        """
        UPDATE ir_act_report_xml
        SET model = 'ghg.emission.factor.line'
        WHERE model = 'ghg.emission.faktor.line'
        """,
    ]
    for q in queries:
        cr.execute(q)
