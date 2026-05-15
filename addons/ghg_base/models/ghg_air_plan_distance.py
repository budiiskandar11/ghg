# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class GhgAirPlanDistance(models.Model):
    _name = "ghg.air.plan.distance"
    _description = "Air travel distance (route)"
    _order = "route, id"
    _rec_name = "name"

    active = fields.Boolean(default=True)
    name = fields.Char(
        compute="_compute_name",
        store=True,
    )
    route = fields.Char(
        required=True,
        index=True,
        help="Route label (e.g. origin–destination or flight corridor).",
    )
    
    distance = fields.Float(
        string="Distance (km)",
        required=True,
        digits=(16, 3),
        help="Great-circle or published route distance in kilometres.",
    )
    air_plane_emission = fields.Float(
        string="Airplane emission (kg CO2e/passenger)",
        digits=(16, 6),
        help="Kilograms CO2e per passenger for this route.",
    )
    emission_factor_id = fields.Many2one(
        "ghg.emission.factor",
        string="Emission factor",
        ondelete="set null",
        index=True,
        domain="[('is_air_plane', '=', True)]",
        help="Optional emission factor marked as airplane factor.",
    )
    consumption = fields.Float(
        string="Consumption",
        digits=(16, 6),
        help="Consumed activity amount (e.g. passengers); unit should match the emission factor activity unit when set.",
    )

    _sql_constraints = [
        (
            "ghg_air_plan_distance_route_uniq",
            "unique(route)",
            "The route label must be unique.",
        ),
    ]

    @api.constrains("distance")
    def _check_distance_positive(self):
        for rec in self:
            if rec.distance is not None and rec.distance < 0:
                raise ValidationError(_("Distance must be zero or positive."))

    @api.constrains("air_plane_emission")
    def _check_air_plane_emission_positive(self):
        for rec in self:
            if rec.air_plane_emission is not None and rec.air_plane_emission < 0:
                raise ValidationError(_("Airplane emission must be zero or positive."))

    @api.constrains("consumption")
    def _check_consumption_positive(self):
        for rec in self:
            if rec.consumption is not None and rec.consumption < 0:
                raise ValidationError(_("Consumption must be zero or positive."))

    @api.depends('route')
    def _compute_name(self):
        for rec in self:
            rec.name = f"{rec.route}"

    def name_get(self):
        result = []
        for rec in self:
            name = f"{rec.route}"
            result.append((rec.id, name))
        return result
