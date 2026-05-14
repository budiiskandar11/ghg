# -*- coding: utf-8 -*-

from odoo import fields, models


class GhgAssetVehicleTag(models.Model):
    _name = "ghg.asset.vehicle.tag"
    _description = "Vehicle tag"
    _order = "sequence, name"

    name = fields.Char(string="Name", required=True, translate=True)
    sequence = fields.Integer(default=10)
    color = fields.Integer(
        string="Color",
        help="Color index for display (0–11).",
    )
    active = fields.Boolean(default=True)
