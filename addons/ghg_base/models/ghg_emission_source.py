# -*- coding: utf-8 -*-

from odoo import fields, models


class GhgEmissionSource(models.Model):
    _name = "ghg.emission.source"
    _description = "GHG emission source (vehicle, machine, etc.)"
    _order = "type, name, id"

    name = fields.Char(string="Name", required=True, translate=True)
    type = fields.Selection(
        [
            ("vehicles", "Vehicles"),
            ("machines", "Machines"),
            ("electricity", "Electricity"),
            ("boiler", "Boiler"),
            ("turbine", "Turbine"),
            ("other_machine", "Other Machine"),
            ("others", "Others"),
        ],
        string="Type",
        required=True,
        index=True,
    )
    emission_category_id = fields.Many2one(
        "ghg.activity.category",
        string="Emission category",
        ondelete="restrict",
        index=True,
    )
    emission_factor_id = fields.Many2one(
        "ghg.emission.factor",
        string="Emission factor",
        ondelete="set null",
        index=True,
    )
    fuel_consumption = fields.Float(
        string="Fuel consumption (km/L)",
        digits=(16, 4),
        help="Fuel economy in kilometres per litre (for vehicle sources).",
    )
    electrical_consumption = fields.Float(
        string="Electrical consumption (W/h)",
        digits=(16, 4),
        help="Electrical energy use in watt-hours (Wh); for electricity-type sources.",
    )
    consumption = fields.Float(
        string="Consumption (kg/h)",
        digits=(16, 4),
        help="Mass consumption rate in kilograms per hour (non-vehicle, non-electricity sources).",
    )
