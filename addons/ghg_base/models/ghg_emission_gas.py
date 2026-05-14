from odoo import api, fields, models


class GhgEmissionGas(models.Model):
    _name = "ghg.emission.gas"
    _description = "GHG gas and global warming potential (GWP)"
    _order = "sequence, symbol, id"
    _rec_name = "name"
    _rec_names_search = ["name", "symbol", "code"]

    name = fields.Char(string="Gas name", required=True, translate=True)
    symbol = fields.Char(
        string="Symbol / formula",
        required=True,
        index=True,
        help="Short identifier, e.g. CO2, CH4, N2O.",
    )
    code = fields.Char(
        string="Technical code",
        required=True,
        copy=False,
        help="Stable unique key for imports and APIs (e.g. CO2_AR6_100).",
    )
    gwp_value = fields.Float(
        string="GWP value",
        required=True,
        digits=(16, 6),
        help="Global warming potential relative to CO2 for the chosen time horizon and assessment.",
    )
    time_horizon_years = fields.Selection(
        [
            ("20", "20-year"),
            ("100", "100-year"),
        ],
        string="Time horizon",
        required=True,
        default="100",
    )
    assessment_report = fields.Selection(
        [
            ("ar4", "IPCC AR4"),
            ("ar5", "IPCC AR5"),
            ("ar6", "IPCC AR6"),
            ("national", "National / other"),
        ],
        string="Assessment / source",
        required=True,
        default="ar6",
    )
    notes = fields.Text(string="Notes", translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        (
            "ghg_emission_gas_code_uniq",
            "unique(code)",
            "Technical code must be unique for each gas record.",
        ),
    ]

    @api.depends("symbol", "name", "assessment_report")
    def _compute_display_name(self):
        selection = self.fields_get(["assessment_report"])["assessment_report"]["selection"]
        labels = dict(selection or [])
        for rec in self:
            ar = labels.get(rec.assessment_report, rec.assessment_report or "")
            rec.display_name = f"[{rec.symbol}] {rec.name} [{ar}]"
