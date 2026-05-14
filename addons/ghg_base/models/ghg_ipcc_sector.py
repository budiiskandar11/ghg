# -*- coding: utf-8 -*-

from odoo import fields, models


class GhgIpccSector(models.Model):
    """Main IPCC source sectors as used in Indonesia national GHG inventories."""

    _name = "ghg.ipcc.sector"
    _description = "IPCC major sector (Indonesia national inventory source categories)"
    _order = "sequence, code"

    name = fields.Char(string="Sector name", required=True, translate=True)
    code = fields.Char(
        string="Code",
        required=True,
        index=True,
        help="Stable code for integration (e.g. ENERGY, IPPU).",
    )
    description = fields.Text(
        string="Description",
        translate=True,
        help="How this sector is defined for national reporting.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("ghg_ipcc_sector_code_unique", "unique(code)", "Sector code must be unique."),
    ]
