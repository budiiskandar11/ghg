# -*- coding: utf-8 -*-

from odoo import _, fields, models


class GhgEmissionItem(models.Model):
    _name = "ghg.emission.items"
    _description = "GHG emission item (debit/credit line per gas)"
    _order = "date desc, facility_id, id desc"

    name = fields.Char(string="Description", translate=True)
    date = fields.Date(
        string="Date",
        required=True,
        default=fields.Date.context_today,
        index=True,
    )
    facility_id = fields.Many2one(
        "ghg.facility",
        string="Facility",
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
    source_id = fields.Many2one(
        "ghg.emission.source",
        string="Emission source",
        ondelete="set null",
        index=True,
    )
    emission_category_id = fields.Many2one(
        "ghg.activity.category",
        string="Emission category",
        ondelete="restrict",
        index=True,
    )
    gas_id = fields.Many2one(
        "ghg.emission.gas",
        string="Gas",
        required=True,
        ondelete="restrict",
        index=True,
    )
    emission_factor_id = fields.Many2one(
        "ghg.emission.factor",
        string="Emission factor",
        ondelete="set null",
        index=True,
    )
    emission_entry_id = fields.Many2one(
        "ghg.emission.entry",
        string="Emission entry",
        ondelete="cascade",
        index=True,
    )
    vehicle_id = fields.Many2one(
        "ghg.asset.vehicle",
        string="Vehicle",
        ondelete="set null",
        index=True,
        check_company=True,
        domain="['&', ('company_id', '=', company_id), ('facility_id', '=', facility_id)]",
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
        related="vehicle_id.vehicle_type",
        store=True,
    )
    co2_e_debit = fields.Float(
        string="CO2e debit",
        digits=(16, 6),
        help="CO2 equivalent debit in tonnes CO2e (t CO2e).",
    )
    co2_e_credit = fields.Float(
        string="CO2e credit",
        digits=(16, 6),
        help="CO2 equivalent credit in tonnes CO2e (t CO2e).",
    )
