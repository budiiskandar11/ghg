# -*- coding: utf-8 -*-

from odoo import api, fields, models


class GhgEmissionFactorLine(models.Model):
    _name = "ghg.emission.factor.line"
    _description = "Emission factor line (per gas)"
    _order = "factor_id, emission_gas_id"
    # Keep legacy table name so upgrades keep existing rows and FKs.
    _table = "ghg_emission_faktor_line"

    factor_id = fields.Many2one(
        "ghg.emission.factor",
        string="Emission factor",
        required=True,
        ondelete="cascade",
        index=True,
    )
    emission_gas_id = fields.Many2one(
        "ghg.emission.gas",
        string="Emission gas",
        required=True,
        ondelete="restrict",
        index=True,
    )
    gwp_100_year = fields.Float(
        string="GWP (100-year)",
        digits=(16, 2),
        compute="_compute_gwp_100_year",
        store=True,
        help="Global warming potential for a 100-year horizon, copied from the gas when its time horizon is 100-year.",
    )
    national_emission_factor_kg_tj = fields.Float(
        string="National emission factor (kg/TJ)",
        digits=(16, 2),
        help="National emission factor for this gas (kg per terajoule), per inventory method.",
    )
    method = fields.Char(
        string="Method",
        translate=True,
        help="Method or reference used for this factor line.",
    )
    travel_emission_factor_kg_km = fields.Float(
        string="Travel emission factor (kg/passenger-km)",
        digits=(16, 8),
        help="Mass of this gas per passenger-kilometre (kg / passenger-km). "
        "On category 3.5 entries, debit uses distance × passengers × this value × GWP (100-year) from the gas.",
    )

    _sql_constraints = [
        (
            "ghg_emission_faktor_line_gas_uniq",
            "unique(factor_id, emission_gas_id)",
            "Each gas can only appear once per emission factor.",
        ),
    ]

    @api.depends(
        "emission_gas_id",
        "emission_gas_id.gwp_value",
        "emission_gas_id.time_horizon_years",
    )
    def _compute_gwp_100_year(self):
        for rec in self:
            gas = rec.emission_gas_id
            if gas and gas.time_horizon_years == "100":
                rec.gwp_100_year = gas.gwp_value
            else:
                rec.gwp_100_year = False
