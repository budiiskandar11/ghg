import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class GhgEmissionEntry(models.Model):
    _name = "ghg.emission.entry"
    _description = "GHG inventory emission line (ISO 14064-1 categories)"
    _order = "activity_date desc, category_id, id desc"

    number = fields.Char(
        string="Number",
        copy=False,
        readonly=True,
        index=True,
        default="/",
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("posted", "Posted"),
        ],
        string="Status",
        default="draft",
        required=True,
        copy=False,
        index=True,
    )
    name = fields.Char(string="Title / reference", translate=True)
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
        string="Operating Unit",
        ondelete="restrict",
        index=True,
        check_company=True,
        domain="[('company_id', '=', company_id)]",
        default=lambda self: self.env["res.users"]._get_default_operating_unit(),
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        related="company_id.currency_id",
        readonly=True,
    )
    price_total = fields.Monetary(
        string="Price total",
        currency_field="currency_id",
        help="Total price or cost for this emission line (optional). "
        "If set together with operating unit, emission factor, activity date, and unit of measure, "
        "quantity is derived from master factor prices (ghg.factor.price) for fuel or electricity factors.",
    )
    activity_date = fields.Date(
        string="Activity date",
        required=True,
        default=fields.Date.context_today,
    )
    category_id = fields.Many2one(
        "ghg.activity.category",
        string="Emission category",
        required=False,
        ondelete="restrict",
        index=True,
    )
    vehicle_required = fields.Boolean(
        string="Vehicle required",
        compute="_compute_vehicle_required",
        help="True when emission category is 1.2 (mobile combustion).",
    )
    quantity = fields.Float(
        string="Quantity",
        digits=(16, 4),
        default=1.0,
        help="Activity amount in the unit of measure selected for this line. "
        "For category 3.5 (business travel), this is the number of passengers for travel debit.",
    )
    unit_id = fields.Many2one(
        "uom.uom",
        string="Unit of measure",
        ondelete="restrict",
        help="Unit for the quantity (e.g. L, kWh, kg).",
    )
    emission_factor_id = fields.Many2one(
        "ghg.emission.factor",
        string="Emission factor",
        ondelete="set null",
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
    emission_source_id = fields.Many2one(
        "ghg.emission.source",
        string="Emission source",
        ondelete="set null",
        index=True,
    )
    
    
    category_banner_title = fields.Char(
        string="Category banner title",
        related="category_id.display_name",
        readonly=True,
    )
    category_banner_note = fields.Text(
        string="Category banner note",
        related="category_id.entry_form_banner_note",
        readonly=True,
    )
    item_ids = fields.One2many(
        "ghg.emission.items",
        "emission_entry_id",
        string="Emission items",
    )
    total_co2e_tonne = fields.Float(
        string="Total (t CO2e)",
        compute="_compute_total_co2e_tonne",
        store=True,
        digits=(16, 6),
        help="Sum of CO2e debit on linked emission items (tonnes CO2e).",
    )
    
    notes = fields.Text(string="Notes", translate=True)
    
    
    
    # category 3.5
    is_category_3_5 = fields.Boolean(
        compute="_compute_is_category_3_5",
        help="Technical: ISO activity category code is 3_5 (business travel).",
    )
    business_travel_selection = fields.Selection(
        selection=[
            ("train", _("Train")),
            ("air_plane", _("Airplane")),
            ("boat", _("Boat")),
            ("car", _("Car")),
        ],
        string="Business travel mode",
        index=True,
    )
    train_route_id = fields.Many2one(
        "ghg.train.travel.distance",
        string="Train route",
        ondelete="set null",
        index=True,
        help="Origin–destination rail distance (category 3.5, train only).",
    )
    air_travel_route_id = fields.Many2one(
        "ghg.air.plan.distance",
        string="Air travel route",
        ondelete="set null",
        index=True,
        help="Master air route (category 3.5, airplane); fills route distance and emission factor when set.",
    )
    route_distance = fields.Float(
        string="Route distance",
        digits=(16, 3),
        help="Total distance of the route (km).",
    )

    @api.onchange("train_route_id")
    def _onchange_train_route_id(self):
        for rec in self:
            if rec.train_route_id:
                rec.route_distance = rec.train_route_id.distance

    @api.onchange("air_travel_route_id")
    def _onchange_air_travel_route_id(self):
        for rec in self:
            if rec.air_travel_route_id:
                rec.route_distance = rec.air_travel_route_id.distance or 0.0
                if rec.air_travel_route_id.emission_factor_id:
                    rec.emission_factor_id = rec.air_travel_route_id.emission_factor_id
        self._onchange_emission_factor_id()
    @api.depends("category_id", "category_id.code")
    def _compute_is_category_3_5(self):
        for rec in self:
            code = (rec.category_id.code or "").strip() if rec.category_id else ""
            rec.is_category_3_5 = code == "3_5"

    @api.onchange("category_id")
    def _onchange_category_business_travel(self):
        for rec in self:
            code = (rec.category_id.code or "").strip() if rec.category_id else ""
            if code != "3_5":
                rec.business_travel_selection = False
                rec.train_route_id = False
                rec.air_travel_route_id = False

    @api.onchange("business_travel_selection")
    def _onchange_business_travel_selection(self):
        for rec in self:
            if rec.business_travel_selection != "train":
                rec.train_route_id = False
            if rec.business_travel_selection != "air_plane":
                rec.air_travel_route_id = False

    @api.depends("category_id", "category_id.code")
    def _compute_vehicle_required(self):
        for rec in self:
            code = (rec.category_id.code or "").strip() if rec.category_id else ""
            rec.vehicle_required = code == "1_2"

    @api.constrains("category_id", "vehicle_id")
    def _check_vehicle_for_category_1_2(self):
        for rec in self:
            if not rec.category_id:
                continue
            if (rec.category_id.code or "").strip() != "1_2":
                continue
            if not rec.vehicle_id:
                raise ValidationError(
                    _(
                        "Vehicle is required for emission category 1.2 (mobile combustion)."
                    )
                )

    @api.onchange(
        "price_total",
        "operating_unit_id",
        "emission_factor_id",
        "activity_date",
        "unit_id",
        "facility_id",
    )
    def _onchange_price_total_quantity(self):
        for rec in self:
            if rec.env.context.get("ghg_skip_quantity_from_price"):
                continue
            new_q = rec._quantity_from_fuel_price_master()
            if new_q is not None:
                rec.quantity = new_q

    @api.onchange("emission_factor_id")
    def _onchange_emission_factor_id(self):
        for rec in self:
            fac = rec.emission_factor_id
            veh = rec.vehicle_id
            if veh and veh.emission_factor_id and fac != veh.emission_factor_id:
                rec.vehicle_id = False
            if fac and fac.unit_id:
                rec.unit_id = fac.unit_id
        self._onchange_price_total_quantity()

    @api.onchange("vehicle_id")
    def _onchange_vehicle_id(self):
        for rec in self:
            if rec.vehicle_id and rec.vehicle_id.emission_factor_id:
                rec.emission_factor_id = rec.vehicle_id.emission_factor_id
        self._onchange_emission_factor_id()

    @api.onchange("facility_id", "operating_unit_id")
    def _onchange_facility_operating_unit(self):
        for rec in self:
            ou = rec.operating_unit_id
            if ou and rec.company_id and ou.company_id != rec.company_id:
                rec.operating_unit_id = self.env["res.users"]._get_default_operating_unit()
            veh = rec.vehicle_id
            if veh:
                if rec.facility_id and veh.facility_id != rec.facility_id:
                    rec.vehicle_id = False
                elif rec.operating_unit_id and veh.operating_unit_id != rec.operating_unit_id:
                    rec.vehicle_id = False
        self._onchange_price_total_quantity()

    @api.depends("item_ids", "item_ids.co2_e_debit")
    def _compute_total_co2e_tonne(self):
        for rec in self:
            rec.total_co2e_tonne = sum(rec.item_ids.mapped("co2_e_debit")) or 0.0

    @api.model
    def _ghg_category_dashboard_extra_series(self, category, domain):
        """Optional extra breakdown for category KPI (per category code).

        Dispatches to ``_ghg_cat_dashboard_series_<sanitized_code>`` when defined
        (see ``ghg_emission_entry_category_dashboard_series.py``).

        Return dict: ``{title, months, series}`` where ``series`` is a list of
        ``{key, label, total, bar_pct, by_month: {YYYY-MM: float}}``.
        """
        code = (category.code or "").strip() if category else ""
        if not code:
            return {"title": "", "months": [], "series": []}
        safe = re.sub(r"[^0-9a-zA-Z_]", "_", code)
        method_name = f"_ghg_cat_dashboard_series_{safe}"
        fn = getattr(self, method_name, None)
        if callable(fn):
            return fn(category, domain)
        return {"title": "", "months": [], "series": []}

    def _quantity_from_fuel_price_master(self):
        """Activity quantity implied by ``price_total`` using ``ghg.factor.price`` unit price.

        Applies to emission factors of type **fuel** or **electricity** (e.g. category 2.1).
        ``fp.price`` is per ``fp.uom_id``; result is in ``self.unit_id``.
        """
        self.ensure_one()
        try:
            price_total = float(self.price_total or 0.0)
        except (TypeError, ValueError):
            return None
        if price_total <= 0:
            return None
        if (
            not self.operating_unit_id
            or not self.emission_factor_id
            or not self.activity_date
            or not self.unit_id
        ):
            return None
        if self.emission_factor_id.emission_type not in ("fuel", "electricity"):
            return None
        ou_id = self.operating_unit_id.id
        fac_id = self.emission_factor_id.id
        if not ou_id or not fac_id:
            return None
        fp = self.env["ghg.factor.price"].find_applicable(
            ou_id,
            fac_id,
            self.activity_date,
        )
        if not fp or not fp.price or fp.price <= 0 or not fp.uom_id:
            return None
        # Currency: allow match if same company currency when master row has no currency yet
        entry_cur = self.currency_id
        fp_cur = fp.currency_id
        if entry_cur and fp_cur and entry_cur.id != fp_cur.id:
            return None
        if not fp_cur and entry_cur:
            ou_company_cur = self.operating_unit_id.company_id.currency_id
            if ou_company_cur and ou_company_cur.id != entry_cur.id:
                return None
        if fp.uom_id == self.unit_id:
            return price_total / fp.price
        if not fp.uom_id._has_common_reference(self.unit_id):
            return None
        qty_in_price_uom = price_total / fp.price
        conv = fp.uom_id._compute_quantity(
            qty_in_price_uom, self.unit_id, raise_if_failure=False
        )
        if conv is False or conv is None:
            return None
        return float(conv)

    def _apply_quantity_from_fuel_price(self):
        """Write ``quantity`` from master factor price when ``price_total`` is set (fuel or electricity)."""
        self.ensure_one()
        if self.env.context.get("ghg_skip_quantity_from_price"):
            return False
        new_q = self._quantity_from_fuel_price_master()
        if new_q is None:
            return False
        if abs((self.quantity or 0.0) - new_q) < 1e-9:
            return False
        self.with_context(ghg_skip_quantity_from_price=True).write({"quantity": new_q})
        return True

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("number", "/") in (False, "/", ""):
                vals["number"] = (
                    self.env["ir.sequence"].next_by_code("ghg.emission.entry") or "/"
                )
        Factor = self.env["ghg.emission.factor"]
        Vehicle = self.env["ghg.asset.vehicle"]
        for vals in vals_list:
            vid = vals.get("vehicle_id")
            if vid and not vals.get("emission_factor_id"):
                veh = Vehicle.browse(vid)
                if veh.emission_factor_id:
                    vals["emission_factor_id"] = veh.emission_factor_id.id
        for vals in vals_list:
            fid = vals.get("emission_factor_id")
            if fid and not vals.get("unit_id"):
                fac = Factor.browse(fid)
                if fac.unit_id:
                    vals["unit_id"] = fac.unit_id.id
        for i, vals in enumerate(vals_list):
            tid = vals.get("train_route_id")
            if tid and "route_distance" not in vals:
                vals = dict(vals)
                vals["route_distance"] = (
                    self.env["ghg.train.travel.distance"].browse(tid).distance or 0.0
                )
                vals_list[i] = vals
        for i, vals in enumerate(vals_list):
            aid = vals.get("air_travel_route_id")
            if not aid:
                continue
            vals = dict(vals)
            route = self.env["ghg.air.plan.distance"].browse(aid)
            if "route_distance" not in vals:
                vals["route_distance"] = route.distance or 0.0
            if "emission_factor_id" not in vals and route.emission_factor_id:
                vals["emission_factor_id"] = route.emission_factor_id.id
            vals_list[i] = vals
        records = super().create(vals_list)
        for rec in records:
            rec._apply_quantity_from_fuel_price()
        for rec in records:
            if rec.emission_factor_id and rec.state == "draft":
                rec._sync_items_from_factor()
        return records

    def write(self, vals):
        if "vehicle_id" in vals and "emission_factor_id" not in vals:
            vid = vals.get("vehicle_id")
            if vid:
                veh = self.env["ghg.asset.vehicle"].browse(vid)
                if veh.emission_factor_id:
                    vals = dict(vals)
                    vals["emission_factor_id"] = veh.emission_factor_id.id
        if "emission_factor_id" in vals and "unit_id" not in vals:
            fid = vals.get("emission_factor_id")
            if fid:
                fac = self.env["ghg.emission.factor"].browse(fid)
                if fac.unit_id:
                    vals = dict(vals)
                    vals["unit_id"] = fac.unit_id.id
        if (
            "business_travel_selection" in vals
            and vals.get("business_travel_selection") != "train"
            and "train_route_id" not in vals
        ):
            vals = dict(vals)
            vals["train_route_id"] = False
        if (
            "business_travel_selection" in vals
            and vals.get("business_travel_selection") != "air_plane"
            and "air_travel_route_id" not in vals
        ):
            vals = dict(vals)
            vals["air_travel_route_id"] = False
        if "train_route_id" in vals and "route_distance" not in vals:
            tid = vals.get("train_route_id")
            if tid:
                vals = dict(vals)
                vals["route_distance"] = (
                    self.env["ghg.train.travel.distance"].browse(tid).distance or 0.0
                )
        if "air_travel_route_id" in vals and "route_distance" not in vals:
            aid = vals.get("air_travel_route_id")
            if aid:
                vals = dict(vals)
                vals["route_distance"] = (
                    self.env["ghg.air.plan.distance"].browse(aid).distance or 0.0
                )
        if "air_travel_route_id" in vals and "emission_factor_id" not in vals:
            aid = vals.get("air_travel_route_id")
            if aid:
                vals = dict(vals)
                fac = self.env["ghg.air.plan.distance"].browse(aid).emission_factor_id
                if fac:
                    vals["emission_factor_id"] = fac.id
        res = super().write(vals)
        if not self.env.context.get("ghg_skip_quantity_from_price"):
            price_qty_keys = (
                "price_total",
                "operating_unit_id",
                "emission_factor_id",
                "activity_date",
                "unit_id",
                "facility_id",
                "vehicle_id",
            )
            if any(k in vals for k in price_qty_keys):
                qty_updated = self.env["ghg.emission.entry"]
                for rec in self:
                    if rec._apply_quantity_from_fuel_price():
                        qty_updated |= rec
                if (
                    qty_updated
                    and not self.env.context.get("ghg_skip_factor_line_sync")
                ):
                    for rec in qty_updated:
                        if rec.state == "draft" and rec.emission_factor_id:
                            rec._sync_items_from_factor()
        if "category_id" in vals:
            for rec in self:
                if rec.item_ids:
                    rec.item_ids.write(
                        {"emission_category_id": rec.category_id.id}
                        if rec.category_id
                        else {"emission_category_id": False}
                    )
            for rec in self:
                code = (rec.category_id.code or "").strip() if rec.category_id else ""
                if code != "3_5" and (
                    rec.business_travel_selection
                    or rec.train_route_id
                    or rec.air_travel_route_id
                ):
                    rec.write(
                        {
                            "business_travel_selection": False,
                            "train_route_id": False,
                            "air_travel_route_id": False,
                        }
                    )
            if (
                "emission_factor_id" not in vals
                and not self.env.context.get("ghg_skip_factor_line_sync")
            ):
                for rec in self:
                    if rec.state == "draft" and rec.emission_factor_id:
                        rec._sync_items_from_factor()
        if "vehicle_id" in vals and "emission_factor_id" not in vals:
            for rec in self:
                if rec.state == "draft" and rec.item_ids:
                    rec.item_ids.write({"vehicle_id": vals.get("vehicle_id")})
        if self.env.context.get("ghg_skip_factor_line_sync"):
            return res
        travel_sync_keys = (
            "quantity",
            "route_distance",
            "train_route_id",
            "air_travel_route_id",
            "business_travel_selection",
        )
        sync_emission_factor = "emission_factor_id" in vals
        sync_travel = any(k in vals for k in travel_sync_keys)
        if sync_emission_factor or sync_travel:
            for rec in self:
                if rec.state != "draft" or not rec.emission_factor_id:
                    continue
                code = (rec.category_id.code or "").strip() if rec.category_id else ""
                if sync_emission_factor or (sync_travel and code == "3_5"):
                    rec._sync_items_from_factor()
        return res

    def _business_travel_distance_km(self):
        """Distance in km for category 3.5 (manual route distance or train master route)."""
        self.ensure_one()
        rd = self.route_distance
        if rd is not None and rd > 0:
            return float(rd)
        if self.train_route_id:
            return float(self.train_route_id.distance or 0.0)
        if self.air_travel_route_id:
            return float(self.air_travel_route_id.distance or 0.0)
        return 0.0

    def _quantity_in_factor_uom(self, factor):
        """Convert ``quantity`` from the entry UoM to the factor activity UoM (same reference tree)."""
        self.ensure_one()
        qty = self.quantity or 0.0
        if not factor or not self.unit_id or not factor.unit_id:
            return qty
        if not self.unit_id._has_common_reference(factor.unit_id):
            return qty
        return self.unit_id._compute_quantity(
            qty, factor.unit_id, raise_if_failure=False
        )

    def _co2_e_debit_from_factor_line(self, factor, line):
        """Compute debit (t CO2e) from factor configuration.

        - Electricity factor: debit = qty * electricity_factor_id
        - Fuel/other factors: debit = (qty × TJ/L × national kg/TJ × GWP) / 1000
        """
        self.ensure_one()
        qty_u = self._quantity_in_factor_uom(factor)
        if factor.emission_type == "electricity":
            # electricity_factor_id is stored in kg CO2e per kWh; debit stores tonnes CO2e.
            return (qty_u * (factor.electricity_factor_id or 0.0)) / 1000.0
        tj_per_l = factor.energy_tj_per_liter or 0.0
        nat_tj = line.national_emission_factor_kg_tj or 0.0
        gwp = line.gwp_100_year or 0.0
        kg_co2e = qty_u * tj_per_l * nat_tj * gwp
        return kg_co2e / 1000.0

    def _co2_e_debit_from_factor_line_cat_3_5(self, factor, line):
        """Category 3.5 (business travel): t CO2e from factor lines *or* skipped when using air route master.

        Airplane + ``air_travel_route_id``: total debit is computed in
        :meth:`_sync_items_from_factor` as ``quantity × route.air_plane_emission / 1000``
        (kg→t) on a single item; this per-line method is not used for that path.

        Otherwise: t CO2e = distance (km) × passengers × travel factor × GWP / 1000.
        """
        self.ensure_one()
        dist_km = self._business_travel_distance_km()
        passengers = self.quantity or 0.0
        gwp = line.gwp_100_year or 0.0
        kg_per_pax_km = line.travel_emission_factor_kg_km or 0.0
        kg_co2e = dist_km * passengers * kg_per_pax_km * gwp
        return kg_co2e / 1000.0

    def _co2_e_debit_from_factor_line_cat_2_1(self, factor, line):
        """Category 2.1 (imported electricity): extension point; defaults to standard factor line logic."""
        self.ensure_one()
        return self._co2_e_debit_from_factor_line(factor, line)

    def _item_sync_debit_method_name(self):
        """Return method name for t CO2e debit per factor line (extend ``match`` for more category codes)."""
        self.ensure_one()
        code = (self.category_id.code or "").strip() if self.category_id else ""
        match code:
            case "2_1":
                return "_co2_e_debit_from_factor_line_cat_2_1"
            case "3_5":
                return "_co2_e_debit_from_factor_line_cat_3_5"
            case _:
                return "_co2_e_debit_from_factor_line"

    def _prepare_ghg_emission_item_name(self, gas, factor_line=None):
        """Build default ``ghg.emission.items`` description from entry number, gas, and optional factor line."""
        self.ensure_one()
        parts = [self.number or "", gas.display_name or ""]
        if factor_line and factor_line.method:
            parts.append(factor_line.method)
        return " — ".join(p for p in parts if p)

    def _prepare_ghg_emission_item_vals(
        self,
        gas,
        co2_e_debit,
        name=None,
        factor_line=None,
        emission_factor=None,
        extra_vals=None,
    ):
        """Return ``vals`` for ``ghg.emission.items`` linked to this entry (override or extend via ``extra_vals``)."""
        self.ensure_one()
        Gas = self.env["ghg.emission.gas"]
        gas = Gas.browse(gas) if isinstance(gas, int) else gas
        factor = emission_factor if emission_factor is not None else self.emission_factor_id
        vals = {
            "name": name
            if name is not None
            else self._prepare_ghg_emission_item_name(gas, factor_line=factor_line),
            "date": self.activity_date,
            "facility_id": self.facility_id.id,
            "source_id": self.emission_source_id.id if self.emission_source_id else False,
            "emission_category_id": self.category_id.id if self.category_id else False,
            "gas_id": gas.id,
            "emission_factor_id": factor.id if factor else False,
            "emission_entry_id": self.id,
            "vehicle_id": self.vehicle_id.id if self.vehicle_id else False,
            "co2_e_debit": co2_e_debit or 0.0,
            "co2_e_credit": 0.0,
        }
        if extra_vals:
            vals.update(extra_vals)
        return vals

    def _sync_items_from_factor(self):
        """Replace emission items with one row per gas line on the selected factor.

        Category 3.5 + airplane + air route: one item with
        ``quantity × air_travel_route_id.air_plane_emission / 1000`` t CO2e (master intensity, kg/passenger).
        """
        self.ensure_one()
        Item = self.env["ghg.emission.items"]
        self.item_ids.unlink()
        factor = self.emission_factor_id
        if not factor:
            return
        code = (self.category_id.code or "").strip() if self.category_id else ""
        if (
            code == "3_5"
            and self.business_travel_selection == "air_plane"
            and self.air_travel_route_id
        ):
            total_t = (
                (self.quantity or 0.0)
                * (self.air_travel_route_id.air_plane_emission or 0.0)
                / 1000.0
            )
            Gas = self.env["ghg.emission.gas"]
            if factor.line_ids:
                line0 = factor.line_ids[0]
                gas = line0.emission_gas_id
                Item.create(
                    self._prepare_ghg_emission_item_vals(
                        gas,
                        total_t,
                        factor_line=line0,
                        emission_factor=factor,
                    )
                )
            else:
                gas = Gas.search([("symbol", "=", "CO2")], limit=1)
                if not gas:
                    return
                route_lbl = self.air_travel_route_id.display_name or ""
                name = " — ".join(
                    p
                    for p in (self.number or "", gas.display_name or "", route_lbl)
                    if p
                )
                Item.create(
                    self._prepare_ghg_emission_item_vals(
                        gas,
                        total_t,
                        name=name,
                        factor_line=None,
                        emission_factor=factor,
                    )
                )
            return
        debit_fn = getattr(self, self._item_sync_debit_method_name())
        for line in factor.line_ids:
            gas = line.emission_gas_id
            debit = debit_fn(factor, line)
            Item.create(
                self._prepare_ghg_emission_item_vals(
                    gas,
                    debit,
                    factor_line=line,
                    emission_factor=factor,
                )
            )

    def action_sync_items_from_factor(self):
        for rec in self:
            if rec.state == "posted":
                raise UserError(
                    _("You cannot sync emission items while the entry is posted.")
                )
            rec._sync_items_from_factor()
        return True

    def copy(self, default=None):
        default = dict(default or {})
        default.setdefault("number", False)
        default.setdefault("state", "draft")
        return super().copy(default)

    def action_post(self):
        self.write({"state": "posted"})

    def action_draft(self):
        self.write({"state": "draft"})

    @api.model
    def get_emission_hub_nav(self):
        """Build left-nav structure for the emission entry hub from ``ghg.activity.category``.

        Categories are included when: active, ``show_in_menu`` is True, they have a hub
        window action for their ``code``, and optional company allow-list matches.
        """
        HUB_ACTION_XML_BY_CODE = {
            "1_1": "ghg_base.action_ghg_emission_entry_category_1_1",
            "1_2": "ghg_base.action_ghg_emission_entry_category_1_2",
            "1_3": "ghg_base.action_ghg_emission_entry_category_1_3",
            "1_4": "ghg_base.action_ghg_emission_entry_category_1_4",
            "1_5": "ghg_base.action_ghg_emission_entry_category_1_5",
            "1_bio": "ghg_base.action_ghg_emission_entry_category_1_bio",
            "2_1": "ghg_base.action_ghg_emission_entry_cat2_imported_electricity",
            "2_2": "ghg_base.action_ghg_emission_entry_category_2_2",
            "3_1": "ghg_base.action_ghg_emission_entry_category_3_1",
            "3_2": "ghg_base.action_ghg_emission_entry_category_3_2",
            "3_3": "ghg_base.action_ghg_emission_entry_category_3_3",
            "3_4": "ghg_base.action_ghg_emission_entry_category_3_4",
            "3_5": "ghg_base.action_ghg_emission_entry_category_3_5",
            "4_1": "ghg_base.action_ghg_emission_entry_category_4_1",
            "4_2": "ghg_base.action_ghg_emission_entry_category_4_2",
            "4_3": "ghg_base.action_ghg_emission_entry_category_4_3",
            "4_4": "ghg_base.action_ghg_emission_entry_category_4_4",
            "4_5": "ghg_base.action_ghg_emission_entry_category_4_5",
            "5_1": "ghg_base.action_ghg_emission_entry_category_5_1",
            "5_2": "ghg_base.action_ghg_emission_entry_category_5_2",
            "5_3": "ghg_base.action_ghg_emission_entry_category_5_3",
            "5_4": "ghg_base.action_ghg_emission_entry_category_5_4",
            "6_other": "ghg_base.action_ghg_emission_entry_category_6_other",
        }

        company = self.env.company
        Category = self.env["ghg.activity.category"]
        domain = [("active", "=", True), ("show_in_menu", "=", True)]
        allowed = company.ghg_emission_hub_category_ids
        if allowed:
            domain.append(("id", "in", allowed.ids))
        categories = Category.search(domain, order="section_id, sequence, id")

        sections_map = {}
        for cat in categories:
            action_xml = HUB_ACTION_XML_BY_CODE.get(cat.code or "")
            if not action_xml:
                continue
            sec = cat.section_id
            if not sec:
                continue
            if sec.id not in sections_map:
                seq = sec.sequence or 0
                if seq in (10, 20, 30, 40, 50, 60):
                    title = _("Category %s") % (seq // 10)
                else:
                    title = sec.name
                sections_map[sec.id] = {
                    "name": title,
                    "_order": seq,
                    "items": [],
                }
            sections_map[sec.id]["items"].append(
                {
                    "name": (cat.menu_name or "").strip() or cat.name,
                    "action": action_xml,
                }
            )

        ordered = sorted(sections_map.values(), key=lambda s: s["_order"])
        out = []
        for block in ordered:
            del block["_order"]
            if block["items"]:
                out.append(block)
        return {"sections": out}

