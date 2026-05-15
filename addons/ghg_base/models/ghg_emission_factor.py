from odoo import api, fields, models


class GhgEmissionFactor(models.Model):
    _name = "ghg.emission.factor"
    _description = "Emission factor (kg CO2e per activity unit)"
    _order = "ipcc_sector_id, name, id"
    _rec_name = "name"

    
    
    name = fields.Char(string="Name", required=True, translate=True)
    reference = fields.Char(string="Reference", translate=False)
    ipcc_sector_id = fields.Many2one(
        "ghg.ipcc.sector",
        string="IPCC sector",
        ondelete="set null",
        index=True,
        help="Main IPCC source sector (national inventory classification).",
    )
    category_id = fields.Many2one(
        "ghg.activity.category",
        string="Emission category",
        ondelete="set null",
        index=True,
        help="When set, this factor is offered for emission entries in this ISO activity category. "
        "Leave empty to use the factor for any category.",
    )
    unit_id = fields.Many2one(
        "uom.uom",
        string="Activity unit",
    )
    density_kg_liter = fields.Float(
        string="Density (kg/L)",
        digits=(16, 6),
        help="Mass density in kilograms per litre, when relevant.",
    )
    ncv_factor = fields.Float(
        string="NCV (TJ/Gg)",
        digits=(16, 4),
        help="Net calorific value in terajoules per gigagram (e.g. 44.3 TJ/Gg for gasoline per ESDM/IPCC). "
        "Used with density (kg/L) to derive TJ per litre: (density / 10⁶) × NCV.",
    )
    energy_tj_per_liter = fields.Float(
        string="Energy (TJ/L)",
        digits=(16, 8),
        compute="_compute_energy_tj_per_liter",
        store=True,
        help="Terajoules per litre of fuel: (density kg/L ÷ 10⁶) × NCV (TJ/Gg).",
    )
    national_emission_factor_kg_tj = fields.Float(
        string="National emission factor (kg/TJ)",
        digits=(16, 2),
        help="National emission factor expressed as kilograms per terajoule (TJ).",
    )

    line_ids = fields.One2many(
        "ghg.emission.factor.line",
        "factor_id",
        string="Gas lines",
    )
    emission_type = fields.Selection(
        [
            ("electricity", "Electricity"),
            ("fuel", "Fuel"),
            ("rail_travel", "Rail Travel"),
            ("other", "Other"),
        ],
        string="Emission type",
        default="fuel",
    )
    is_electricity = fields.Boolean(default=False)
    electricity_factor_id = fields.Float("Electricity factor (kg/kWh)", digits=(16, 2))
    is_air_plane = fields.Boolean(
        string="Airplane factor",
        default=False,
        help="When set, use the per-passenger intensity below for airplane business travel.",
    )
    air_plane_emission = fields.Float(
        string="Airplane emission (kg CO2e/passenger)",
        digits=(16, 6),
        help="Kilograms CO2e per passenger for this factor (airplane / category 3.5).",
    )

    active = fields.Boolean(default=True)

    @api.depends("density_kg_liter", "ncv_factor")
    def _compute_energy_tj_per_liter(self):
        """TJ/L = (kg/L → Gg/L) × NCV (TJ/Gg); see ESDM/IPCC liquid-fuel methodology."""
        for rec in self:
            d = rec.density_kg_liter or 0.0
            ncv = rec.ncv_factor or 0.0
            if d and ncv:
                rec.energy_tj_per_liter = (d / 1_000_000.0) * ncv
            else:
                rec.energy_tj_per_liter = 0.0
