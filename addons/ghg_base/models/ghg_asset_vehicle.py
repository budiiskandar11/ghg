# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class GhgAssetVehicle(models.Model):
    _name = "ghg.asset.vehicle"
    _description = "Fleet / vehicle asset (GHG)"
    _order = "sequence, name, id"
    _rec_names_search = ["name", "vehicle_number"]

    name = fields.Char(string="Name", required=True, translate=True)
    sequence = fields.Integer(default=10)
    vehicle_number = fields.Char(
        string="Vehicle number",
        index=True,
        copy=False,
        help="Plate or fleet number.",
    )
    vehicle_type = fields.Selection(
        selection=[
            ("car", _("Car")),
            ("motocycle", _("Motorcycle")),
            ("dump_truck", _("Dump truck")),
            ("heavy_vehicle", _("Heavy vehicle")),
        ],
        string="Vehicle type",
        index=True,
    )
    facility_id = fields.Many2one(
        "ghg.facility",
        string="Facility",
        required=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="facility_id.company_id",
        store=True,
        readonly=True,
        index=True,
    )
    operating_unit_id = fields.Many2one(
        "operating.unit",
        string="Operating unit",
        ondelete="restrict",
        index=True,
        check_company=True,
        domain="[('company_id', '=', company_id)]",
        default=lambda self: self.env["res.users"]._get_default_operating_unit(),
    )
    tag_ids = fields.Many2many(
        "ghg.asset.vehicle.tag",
        "ghg_asset_vehicle_vehicle_tag_rel",
        "vehicle_id",
        "tag_id",
        string="Tags",
    )
    emission_factor_id = fields.Many2one(
        "ghg.emission.factor",
        string="Emission factor",
        ondelete="set null",
        index=True,
    )
    image = fields.Image(
        string="Image",
        max_width=1024,
        max_height=1024,
    )
    active = fields.Boolean(default=True)

    @api.depends("name", "vehicle_number")
    def _compute_display_name(self):
        for rec in self:
            num = (rec.vehicle_number or "").strip()
            nm = (rec.name or "").strip()
            if num and nm:
                rec.display_name = f"{num} ({nm})"
            elif num:
                rec.display_name = num
            elif nm:
                rec.display_name = nm
            else:
                rec.display_name = _("Vehicle")

    @api.constrains("operating_unit_id", "facility_id")
    def _check_ou_matches_facility_company(self):
        for rec in self:
            if not rec.operating_unit_id or not rec.facility_id:
                continue
            if rec.operating_unit_id.company_id != rec.facility_id.company_id:
                raise ValidationError(
                    _("Operating unit must belong to the same company as the facility.")
                )
