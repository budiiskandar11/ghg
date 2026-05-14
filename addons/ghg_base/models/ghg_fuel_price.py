# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class GhgFactorPrice(models.Model):
    _name = "ghg.factor.price"
    _table = "ghg_fuel_price"
    _description = "Emission factor price reference per operating unit"
    _order = "date_from desc, operating_unit_id, emission_factor_id, id"
    _rec_names_search = ["name", "fuel_note", "emission_factor_id"]

    name = fields.Char(
        string="Label",
        compute="_compute_name",
        store=True,
        index=True,
    )
    operating_unit_id = fields.Many2one(
        "operating.unit",
        string="Operating unit (branch)",
        required=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="operating_unit_id.company_id",
        store=True,
        readonly=True,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        related="company_id.currency_id",
        readonly=True,
    )
    emission_factor_id = fields.Many2one(
        "ghg.emission.factor",
        string="Emission factor",
        required=True,
        ondelete="restrict",
        index=True,
        domain="[('active', '=', True), ('emission_type', 'in', ['fuel', 'electricity'])]",
        help="Which fuel / emission factor this price row applies to (same master as inventory factors).",
    )
    fuel_note = fields.Char(
        string="Note",
        help="Optional detail (depot, contract, price source, etc.).",
    )
    date_from = fields.Date(
        string="Valid from",
        required=True,
        index=True,
        default=fields.Date.context_today,
    )
    date_to = fields.Date(
        string="Valid to",
        help="Leave empty if this price has no end date.",
    )
    uom_id = fields.Many2one(
        "uom.uom",
        string="Unit of measure",
        required=True,
        ondelete="restrict",
        default=lambda self: self._default_uom_liter(),
        help="Price is per this unit (often the factor activity unit, e.g. liter).",
    )
    price = fields.Monetary(
        string="Price",
        currency_field="currency_id",
        required=True,
    )
    active = fields.Boolean(default=True)

    @api.model
    def _default_uom_liter(self):
        return self.env.ref("uom.product_uom_litre", raise_if_not_found=False)

    @api.model
    def find_applicable(self, operating_unit_id, emission_factor_id, as_of_date):
        """Master factor-price row for OU + factor on a given date (latest ``date_from`` wins)."""
        if not operating_unit_id or not emission_factor_id or not as_of_date:
            return self.browse()
        as_of = fields.Date.to_date(as_of_date)
        return self.search(
            [
                ("operating_unit_id", "=", operating_unit_id),
                ("emission_factor_id", "=", emission_factor_id),
                ("active", "=", True),
                ("date_from", "<=", as_of),
                "|",
                ("date_to", "=", False),
                ("date_to", ">=", as_of),
            ],
            order="date_from desc, id desc",
            limit=1,
        )

    @api.model_create_multi
    def create(self, vals_list):
        Factor = self.env["ghg.emission.factor"]
        for vals in vals_list:
            fid = vals.get("emission_factor_id")
            if fid and not vals.get("uom_id"):
                fac = Factor.browse(fid)
                if fac.unit_id:
                    vals["uom_id"] = fac.unit_id.id
        return super().create(vals_list)

    @api.onchange("emission_factor_id")
    def _onchange_emission_factor_id(self):
        for rec in self:
            fac = rec.emission_factor_id
            if fac and fac.unit_id:
                rec.uom_id = fac.unit_id

    @api.depends(
        "operating_unit_id",
        "operating_unit_id.display_name",
        "emission_factor_id",
        "emission_factor_id.display_name",
        "fuel_note",
        "date_from",
    )
    def _compute_name(self):
        for rec in self:
            ou = rec.operating_unit_id.display_name or ""
            label = rec.emission_factor_id.display_name or ""
            if rec.fuel_note:
                label = "%s (%s)" % (label, rec.fuel_note) if label else rec.fuel_note
            parts = [p for p in (ou, label, rec.date_from) if p]
            rec.name = " — ".join(str(p) for p in parts)

    @api.constrains("emission_factor_id")
    def _check_factor_is_supported(self):
        for rec in self:
            if rec.emission_factor_id and rec.emission_factor_id.emission_type not in ("fuel", "electricity"):
                raise ValidationError(
                    _("Factor price lines must use emission type Fuel or Electricity.")
                )

    @api.constrains("date_from", "date_to")
    def _check_dates(self):
        for rec in self:
            if rec.date_to and rec.date_from and rec.date_to < rec.date_from:
                raise ValidationError(_("Valid to must be on or after Valid from."))
