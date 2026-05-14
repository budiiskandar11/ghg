# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class GhgTrainTravelDistance(models.Model):
    _name = "ghg.train.travel.distance"
    _description = "Train travel distance (origin–destination)"
    _order = "origin, destination"
    _rec_name = "name"

    active = fields.Boolean(default=True)
    name = fields.Char(
        compute="_compute_name",
        store=True,
    )
    origin = fields.Char(
        required=True,
        index=True,
        help="Origin station or place label (e.g. city / station name).",
    )
    destination = fields.Char(
        required=True,
        index=True,
        help="Destination station or place label.",
    )
    distance = fields.Float(
        string="Distance (km)",
        required=True,
        digits=(16, 3),
        help="Rail distance between origin and destination in kilometres.",
    )

    _sql_constraints = [
        (
            "ghg_train_travel_distance_origin_dest_uniq",
            "unique(origin, destination)",
            "An origin–destination pair must be unique.",
        ),
    ]

    @api.constrains("distance")
    def _check_distance_positive(self):
        for rec in self:
            if rec.distance is not None and rec.distance < 0:
                raise ValidationError(_("Distance must be zero or positive."))

    
    @api.depends("origin", "destination")
    def _compute_name(self):
        for rec in self:
            rec.name = f"{rec.origin} - {rec.destination}"
    
    def name_get(self):
        result = []
        for rec in self:
            name = f"{rec.origin} - {rec.destination}"
            result.append((rec.id, name))
        return result
