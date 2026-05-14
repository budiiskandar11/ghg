# -*- coding: utf-8 -*-
"""Assign ir.sequence numbers to emission entries that still use the placeholder."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    Entry = env["ghg.emission.entry"].sudo()
    bad = Entry.search([("number", "in", [False, "/", ""])])
    if not bad:
        return
    seq = env["ir.sequence"].sudo()
    for rec in bad:
        n = seq.next_by_code("ghg.emission.entry")
        if n:
            rec.write({"number": n})
