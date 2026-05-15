# -*- coding: utf-8 -*-
"""Aggregates for the GHG backend dashboard (emission items)."""

from collections import defaultdict

from odoo import _, api, fields, models


class GhgEmissionDashboard(models.AbstractModel):
    _name = "ghg.emission.dashboard"
    _description = "GHG emission dashboard aggregates"

    @api.model
    def _net_tonne(self, row):
        debit = row.get("co2_e_debit") or 0.0
        credit = row.get("co2_e_credit") or 0.0
        return debit - credit

    @api.model
    def _base_domain(self, date_from, date_to):
        domain = []
        if date_from:
            domain.append(("date", ">=", date_from))
        if date_to:
            domain.append(("date", "<=", date_to))
        if self.env.context.get("allowed_company_ids"):
            domain.append(("company_id", "in", self.env.context["allowed_company_ids"]))
        return domain

    @api.model
    def _dashboard_drill_domain(self):
        """Extra ghg.emission.items domain from client drill context (nested dashboard)."""
        dom = []
        ctx = self.env.context
        gas = ctx.get("ghg_drill_gas")
        if gas == "other":
            dom.append(("gas_id.symbol", "not in", ["CO2", "CH4", "N2O"]))
        elif gas in ("CO2", "CH4", "N2O"):
            dom.append(("gas_id.symbol", "=", gas))
        cat_id = ctx.get("ghg_drill_emission_category_id")
        if cat_id not in (None, False, ""):
            try:
                dom.append(("emission_category_id", "=", int(cat_id)))
            except (TypeError, ValueError):
                pass
        sec_id = ctx.get("ghg_drill_section_id")
        if sec_id not in (None, False, ""):
            try:
                dom.append(("emission_category_id.section_id", "=", int(sec_id)))
            except (TypeError, ValueError):
                pass
        if ctx.get("ghg_drill_no_facility"):
            dom.append(("facility_id", "=", False))
        else:
            fac_id = ctx.get("ghg_drill_facility_id")
            if fac_id not in (None, False, ""):
                try:
                    dom.append(("facility_id", "=", int(fac_id)))
                except (TypeError, ValueError):
                    pass
        return dom

    @api.model
    def _section_inventory_dashboard(
        self,
        Item,
        domain,
        section,
        date_from,
        date_to,
        max_facility_cols=12,
    ):
        """Table (line × facility) + monthly totals for one ISO emission section."""
        out = {
            "title": "",
            "section_id": False,
            "facility_columns": [],
            "rows": [],
            "by_month": [],
            "colspan": 2,
        }
        if not section:
            return out

        Facility = self.env["ghg.facility"]
        sec_domain = domain + [("emission_category_id.section_id", "=", section.id)]

        pair_groups = Item.read_group(
            sec_domain,
            ["co2_e_debit:sum", "co2_e_credit:sum"],
            ["emission_category_id", "facility_id"],
            lazy=False,
        )
        cell_net = defaultdict(float)
        fac_tot = defaultdict(float)
        for row in pair_groups:
            pair_cat = row.get("emission_category_id")
            cid = pair_cat[0] if pair_cat else False
            pair_fac = row.get("facility_id")
            fid = pair_fac[0] if pair_fac else False
            net = self._net_tonne(row)
            cell_net[(cid, fid)] += net
            fac_tot[fid] += net

        def _facility_label(fid):
            if fid is False:
                return _("No facility")
            return Facility.browse(fid).display_name

        sorted_fids = sorted(
            fac_tot.keys(),
            key=lambda f: (-fac_tot[f], _facility_label(f)),
        )
        display_fids = sorted_fids[:max_facility_cols]
        others_fids = sorted_fids[max_facility_cols:]

        facility_columns = []
        for fid in display_fids:
            if fid is False:
                facility_columns.append(
                    {"id": False, "key": "fac_none", "name": _("No facility")}
                )
            else:
                facility_columns.append(
                    {"id": fid, "key": "fac_%s" % fid, "name": _facility_label(fid)}
                )
        if others_fids:
            facility_columns.append(
                {"id": False, "key": "fac_others", "name": _("Others")}
            )

        Category = self.env["ghg.activity.category"]
        categories = Category.search(
            [("section_id", "=", section.id), ("active", "=", True)],
            order="sequence, id",
        )
        rows = []
        for cat in categories:
            tonne = sum(
                net for (cid, _fid), net in cell_net.items() if cid == cat.id
            )
            by_facility = []
            for fid in display_fids:
                by_facility.append(round(cell_net.get((cat.id, fid), 0.0), 6))
            if others_fids:
                osum = sum(cell_net.get((cat.id, fx), 0.0) for fx in others_fids)
                by_facility.append(round(osum, 6))
            rows.append(
                {
                    "code": cat.code,
                    "category_id": cat.id,
                    "name": cat.name,
                    "tonne": round(tonne, 6),
                    "by_facility": by_facility,
                }
            )

        month_net = defaultdict(float)
        for it in Item.search(sec_domain):
            if not it.date:
                continue
            month_net[(it.date.year, it.date.month)] += (
                (it.co2_e_debit or 0.0) - (it.co2_e_credit or 0.0)
            )

        by_month = []
        y, mo = date_from.year, date_from.month
        while y < date_to.year or (y == date_to.year and mo <= date_to.month):
            ton = month_net.get((y, mo), 0.0)
            by_month.append(
                {
                    "key": "%04d-%02d" % (y, mo),
                    "year": y,
                    "month": mo,
                    "tonne": round(ton, 6),
                }
            )
            mo += 1
            if mo > 12:
                mo = 1
                y += 1

        out.update(
            {
                "title": section.name,
                "section_id": section.id,
                "facility_columns": facility_columns,
                "rows": rows,
                "by_month": by_month,
                "colspan": 2 + len(facility_columns),
            }
        )
        return out

    @api.model
    def get_dashboard_data(self, date_from=None, date_to=None):
        """Return JSON-serializable aggregates for the GHG dashboard (tonnes CO2e)."""
        from datetime import date as date_cls

        Item = self.env["ghg.emission.items"]
        Gas = self.env["ghg.emission.gas"]
        Section = self.env["ghg.emission.section"]

        today = fields.Date.context_today(self)
        if date_from:
            date_from = fields.Date.to_date(date_from)
        if date_to:
            date_to = fields.Date.to_date(date_to)
        if not date_to:
            date_to = today
        if not date_from:
            date_from = date_cls(today.year, 1, 1)

        domain = self._base_domain(date_from, date_to) + self._dashboard_drill_domain()

        gas_groups = Item.read_group(
            domain,
            ["co2_e_debit:sum", "co2_e_credit:sum"],
            ["gas_id"],
            lazy=False,
        )
        co2_t, ch4_t, n2o_t, other_t = 0.0, 0.0, 0.0, 0.0
        for row in gas_groups:
            gid = row["gas_id"] and row["gas_id"][0]
            net = self._net_tonne(row)
            if not gid:
                other_t += net
                continue
            sym = (Gas.browse(gid).symbol or "").strip().upper()
            if sym == "CO2":
                co2_t += net
            elif sym == "CH4":
                ch4_t += net
            elif sym == "N2O":
                n2o_t += net
            else:
                other_t += net
        total_co2e = co2_t + ch4_t + n2o_t + other_t

        scope_totals = {"1": 0.0, "2": 0.0, "3": 0.0}
        for it in Item.search(domain):
            scope = it.emission_category_id.scope if it.emission_category_id else False
            if scope in scope_totals:
                scope_totals[scope] += (it.co2_e_debit or 0.0) - (it.co2_e_credit or 0.0)
        scope_breakdown = []
        for scope, label in (("1", _("Scope 1")), ("2", _("Scope 2")), ("3", _("Scope 3"))):
            ton = round(scope_totals[scope], 6)
            pct = (100.0 * ton / total_co2e) if total_co2e else 0.0
            scope_breakdown.append(
                {
                    "scope": scope,
                    "label": label,
                    "tonne": ton,
                    "pct": round(pct, 2),
                }
            )

        direct_section = self.env.ref(
            "ghg_base.emissions_section_cat1",
            raise_if_not_found=False,
        )
        category1_title = (
            direct_section.name
            if direct_section
            else _("Category 1: Direct GHG emissions and removals in tonnes CO2e")
        )

        c1 = self._section_inventory_dashboard(
            Item, domain, direct_section, date_from, date_to
        )
        if not c1["title"] and category1_title:
            c1["title"] = category1_title

        section_seq_to_label = {
            20: _("Category 2"),
            30: _("Category 3"),
            40: _("Category 4"),
            50: _("Category 5"),
            60: _("Category 6"),
        }
        sections_by_seq = {
            s.sequence: s
            for s in Section.search(
                [("sequence", "in", list(section_seq_to_label.keys()))]
            )
        }

        cat2_sec = sections_by_seq.get(20)
        cat3_sec = sections_by_seq.get(30)
        cat4_sec = sections_by_seq.get(40)
        cat5_sec = sections_by_seq.get(50)
        cat6_sec = sections_by_seq.get(60)
        c2 = self._section_inventory_dashboard(
            Item, domain, cat2_sec, date_from, date_to
        )
        c3 = self._section_inventory_dashboard(
            Item, domain, cat3_sec, date_from, date_to
        )
        c4 = self._section_inventory_dashboard(
            Item, domain, cat4_sec, date_from, date_to
        )
        c5 = self._section_inventory_dashboard(
            Item, domain, cat5_sec, date_from, date_to
        )
        c6 = self._section_inventory_dashboard(
            Item, domain, cat6_sec, date_from, date_to
        )

        total_month_net = defaultdict(float)
        for it in Item.search(domain):
            if not it.date:
                continue
            total_month_net[(it.date.year, it.date.month)] += (
                (it.co2_e_debit or 0.0) - (it.co2_e_credit or 0.0)
            )
        total_by_month = []
        y, mo = date_from.year, date_from.month
        while y < date_to.year or (y == date_to.year and mo <= date_to.month):
            total_by_month.append(
                {
                    "key": "%04d-%02d" % (y, mo),
                    "year": y,
                    "month": mo,
                    "tonne": round(total_month_net.get((y, mo), 0.0), 6),
                }
            )
            mo += 1
            if mo > 12:
                mo = 1
                y += 1
        total_by_year = []
        for yy in range(date_from.year, date_to.year + 1):
            total_by_year.append(
                {
                    "key": str(yy),
                    "year": yy,
                    "tonne": round(
                        sum(
                            total_month_net.get((yy, mm), 0.0)
                            for mm in range(1, 13)
                        ),
                        6,
                    ),
                }
            )
        mom_pct = False
        if len(total_by_month) >= 2:
            cur = total_by_month[-1]["tonne"]
            prev = total_by_month[-2]["tonne"]
            if prev:
                mom_pct = round(((cur - prev) / prev) * 100.0, 2)
        yoy_pct = False
        if len(total_by_year) >= 2:
            cur_y = total_by_year[-1]["tonne"]
            prev_y = total_by_year[-2]["tonne"]
            if prev_y:
                yoy_pct = round(((cur_y - prev_y) / prev_y) * 100.0, 2)

        fac_tonne = defaultdict(float)
        for it in Item.search(domain):
            fid = it.facility_id.id if it.facility_id else False
            fac_tonne[fid] += (it.co2_e_debit or 0.0) - (it.co2_e_credit or 0.0)

        Facility = self.env["ghg.facility"]

        def _facility_row_label(fid):
            if not fid:
                return _("No facility")
            return Facility.browse(fid).display_name

        facility_rows = []
        for fid, tonne in sorted(
            fac_tonne.items(),
            key=lambda ft: (-ft[1], _facility_row_label(ft[0])),
        )[:20]:
            facility_rows.append(
                {
                    "id": fid if fid else False,
                    "name": _facility_row_label(fid),
                    "tonne": round(tonne, 6),
                }
            )
        max_fac = max((r["tonne"] for r in facility_rows), default=0.0) or 1.0
        for r in facility_rows:
            r["bar_pct"] = round(100.0 * r["tonne"] / max_fac, 2) if max_fac else 0.0

        company_ids = list(
            self.env.context.get("allowed_company_ids") or [self.env.company.id]
        )

        return {
            "period": {
                "from": fields.Date.to_string(date_from),
                "to": fields.Date.to_string(date_to),
            },
            "company_ids": company_ids,
            "cards": {
                "co2e": round(total_co2e, 6),
                "co2": round(co2_t, 6),
                "ch4": round(ch4_t, 6),
                "n2o": round(n2o_t, 6),
                "other": round(other_t, 6),
            },
            "scope_breakdown": scope_breakdown,
            "total_by_month": total_by_month,
            "total_by_year": total_by_year,
            "total_trends": {
                "mom_pct": mom_pct,
                "yoy_pct": yoy_pct,
            },
            "category1_title": c1["title"],
            "category1_section_id": c1.get("section_id") or False,
            "category1_facility_columns": c1["facility_columns"],
            "category1_rows": c1["rows"],
            "category1_colspan": c1["colspan"],
            "category1_by_month": c1["by_month"],
            "category2_title": c2["title"],
            "category2_section_id": c2.get("section_id") or False,
            "category2_facility_columns": c2["facility_columns"],
            "category2_rows": c2["rows"],
            "category2_colspan": c2["colspan"],
            "category2_by_month": c2["by_month"],
            "category3_title": c3["title"],
            "category3_section_id": c3.get("section_id") or False,
            "category3_facility_columns": c3["facility_columns"],
            "category3_rows": c3["rows"],
            "category3_colspan": c3["colspan"],
            "category3_by_month": c3["by_month"],
            "category4_title": c4["title"],
            "category4_section_id": c4.get("section_id") or False,
            "category4_facility_columns": c4["facility_columns"],
            "category4_rows": c4["rows"],
            "category4_colspan": c4["colspan"],
            "category4_by_month": c4["by_month"],
            "category5_title": c5["title"],
            "category5_section_id": c5.get("section_id") or False,
            "category5_facility_columns": c5["facility_columns"],
            "category5_rows": c5["rows"],
            "category5_colspan": c5["colspan"],
            "category5_by_month": c5["by_month"],
            "category6_title": c6["title"],
            "category6_section_id": c6.get("section_id") or False,
            "category6_facility_columns": c6["facility_columns"],
            "category6_rows": c6["rows"],
            "category6_colspan": c6["colspan"],
            "category6_by_month": c6["by_month"],
            "facility_top": facility_rows,
        }

    @api.model
    def get_emission_type_dashboard_data(self, date_from=None, date_to=None):
        """Aggregates for the emission-type dashboard (t CO2e by factor.emission_type)."""
        from datetime import date as date_cls

        Item = self.env["ghg.emission.items"]
        Factor = self.env["ghg.emission.factor"]

        today = fields.Date.context_today(self)
        if date_from:
            date_from = fields.Date.to_date(date_from)
        if date_to:
            date_to = fields.Date.to_date(date_to)
        if not date_to:
            date_to = today
        if not date_from:
            date_from = date_cls(today.year, 1, 1)

        domain = self._base_domain(date_from, date_to)
        type_order = ("electricity", "fuel", "rail_travel", "other", "unknown")
        sel_dict = dict(
            Factor._fields["emission_type"]._description_selection(self.env)
        )

        def _type_label(key):
            if key == "unknown":
                return _("No emission factor")
            return sel_dict.get(key) or str(key)

        by_type = defaultdict(float)
        month_type = defaultdict(lambda: defaultdict(float))

        for it in Item.search(domain):
            if not it.date:
                continue
            net = (it.co2_e_debit or 0.0) - (it.co2_e_credit or 0.0)
            if it.emission_factor_id:
                typ = it.emission_factor_id.emission_type or "other"
            else:
                typ = "unknown"
            by_type[typ] += net
            month_type[(it.date.year, it.date.month)][typ] += net

        total = sum(by_type.values(), 0.0)

        totals_by_type = []
        for key in type_order:
            ton = float(by_type.get(key, 0.0))
            totals_by_type.append(
                {
                    "key": key,
                    "label": _type_label(key),
                    "tonne": round(ton, 6),
                    "pct": round((100.0 * ton / total), 2) if total else 0.0,
                }
            )
        for key, ton in by_type.items():
            if key in type_order:
                continue
            totals_by_type.append(
                {
                    "key": key,
                    "label": _type_label(key),
                    "tonne": round(float(ton), 6),
                    "pct": round((100.0 * float(ton) / total), 2) if total else 0.0,
                }
            )

        by_month = []
        y, mo = date_from.year, date_from.month
        while y < date_to.year or (y == date_to.year and mo <= date_to.month):
            mt = month_type.get((y, mo), {})
            month_total = sum(mt.values(), 0.0)
            bd = {k: round(float(mt.get(k, 0.0)), 6) for k in type_order}
            for k, v in mt.items():
                if k not in bd:
                    bd[k] = round(float(v), 6)
            by_month.append(
                {
                    "key": "%04d-%02d" % (y, mo),
                    "year": y,
                    "month": mo,
                    "total": round(month_total, 6),
                    "by_type": bd,
                }
            )
            mo += 1
            if mo > 12:
                mo = 1
                y += 1

        max_bar = max((r["total"] for r in by_month), default=0.0) or 1.0
        for r in by_month:
            r["bar_pct"] = round(100.0 * r["total"] / max_bar, 2) if max_bar else 0.0

        max_type = max((r["tonne"] for r in totals_by_type), default=0.0) or 1.0
        for r in totals_by_type:
            r["bar_pct"] = round(100.0 * r["tonne"] / max_type, 2) if max_type else 0.0

        company_ids = list(
            self.env.context.get("allowed_company_ids") or [self.env.company.id]
        )

        return {
            "period": {
                "from": fields.Date.to_string(date_from),
                "to": fields.Date.to_string(date_to),
            },
            "company_ids": company_ids,
            "type_order": list(type_order),
            "totals_by_type": totals_by_type,
            "total_co2e": round(total, 6),
            "by_month": by_month,
        }

    @api.model
    def get_entry_category_dashboard_data(self, category_id, date_from=None, date_to=None):
        """KPI payload for one emission category: totals by calendar month and operating unit.

        Used by the category list KPI strip and the standalone hub. Optional ``extra`` block
        comes from :meth:`ghg.emission.entry._ghg_category_dashboard_extra_series`
        (e.g. 1_2 by vehicle type, 3_5 by business travel mode).
        """
        from datetime import date as date_cls

        Entry = self.env["ghg.emission.entry"]
        Category = self.env["ghg.activity.category"]
        OU = self.env["operating.unit"]

        try:
            cid = int(category_id)
        except (TypeError, ValueError):
            return {"error": _("Invalid category.")}
        cat = Category.browse(cid)
        if not cat.exists():
            return {"error": _("Unknown category.")}

        today = fields.Date.context_today(self)
        if date_from:
            date_from = fields.Date.to_date(date_from)
        if date_to:
            date_to = fields.Date.to_date(date_to)
        if not date_to:
            date_to = today
        if not date_from:
            date_from = date_cls(today.year, 1, 1)

        domain = [("category_id", "=", cat.id)]
        domain.append(("activity_date", ">=", date_from))
        domain.append(("activity_date", "<=", date_to))
        if self.env.context.get("allowed_company_ids"):
            domain.append(("company_id", "in", self.env.context["allowed_company_ids"]))

        by_month_tot = defaultdict(float)
        by_ou_tot = defaultdict(float)
        month_ou_tot = defaultdict(lambda: defaultdict(float))
        month_set = set()

        for e in Entry.search(domain):
            if not e.activity_date:
                continue
            mk = e.activity_date.strftime("%Y-%m")
            month_set.add(mk)
            t = e.total_co2e_tonne or 0.0
            by_month_tot[mk] += t
            ou_id = e.operating_unit_id.id if e.operating_unit_id else False
            by_ou_tot[ou_id] += t
            month_ou_tot[mk][ou_id] += t

        month_keys_sorted = sorted(month_set)
        mx_m = max((abs(v) for v in by_month_tot.values()), default=0.0) or 1.0
        by_month = []
        for mk in month_keys_sorted:
            ton = by_month_tot[mk]
            by_month.append(
                {
                    "key": mk,
                    "year": int(mk[:4]),
                    "month": int(mk[5:7]),
                    "total": round(ton, 6),
                    "bar_pct": round(100.0 * abs(ton) / mx_m, 2) if mx_m else 0.0,
                }
            )

        ou_ids = sorted(by_ou_tot.keys(), key=lambda oid: (-by_ou_tot[oid], oid or 0))
        mx_ou = max((abs(by_ou_tot[ou]) for ou in ou_ids), default=0.0) or 1.0
        ou_real_ids = [oid for oid in ou_ids if oid]
        ou_records = {r.id: r for r in OU.browse(ou_real_ids)}
        by_operating_unit = []
        for ou_id in ou_ids:
            if not ou_id:
                name = _("No operating unit")
                chart_color = ""
            else:
                ou_rec = ou_records.get(ou_id)
                name = ou_rec.display_name if ou_rec else ""
                chart_color = ou_rec.ghg_dashboard_chart_color() if ou_rec else ""
            ton = by_ou_tot[ou_id]
            by_operating_unit.append(
                {
                    "id": ou_id,
                    "name": name,
                    "total": round(ton, 6),
                    "bar_pct": round(100.0 * abs(ton) / mx_ou, 2) if mx_ou else 0.0,
                    "chart_color": chart_color,
                    "by_month": {
                        mk: round(month_ou_tot[mk].get(ou_id, 0.0), 6)
                        for mk in month_keys_sorted
                    },
                }
            )

        grand = sum(by_month_tot.values(), 0.0)
        extra = Entry._ghg_category_dashboard_extra_series(cat, domain)

        company_ids = list(
            self.env.context.get("allowed_company_ids") or [self.env.company.id]
        )

        return {
            "category": {
                "id": cat.id,
                "name": cat.display_name,
                "code": cat.code or "",
            },
            "period": {
                "from": fields.Date.to_string(date_from),
                "to": fields.Date.to_string(date_to),
            },
            "company_ids": company_ids,
            "total_co2e": round(grand, 6),
            "by_month": by_month,
            "by_operating_unit": by_operating_unit,
            "months": month_keys_sorted,
            "extra": extra,
        }

    @api.model
    def get_public_footprint_data(self, year, company_id=False):
        """
        Snapshot for public website: net t CO₂e by GHG Protocol scope for one company
        and calendar *year*, plus comparison to calendar year 2019 baseline (all scopes).

        Intended to be called from a public ``http.route`` with ``company_id`` taken
        from ``website.company_id`` only (never from untrusted query parameters).
        """
        from datetime import date as date_cls

        Item = self.env["ghg.emission.items"]
        year = int(year or date_cls.today().year)
        if year < 2000 or year > 2100:
            year = date_cls.today().year
        if not company_id:
            return {
                "year": year,
                "company_name": "",
                "scope1": 0.0,
                "scope2": 0.0,
                "scope3": 0.0,
                "total_all": 0.0,
                "total_s12": 0.0,
                "baseline_2019": 0.0,
                "delta_vs_baseline": 0.0,
                "reduction_pct": 0.0,
                "netzero_fill_pct": 0.0,
                "marker_pct": 0.0,
                "has_company": False,
                "branch_locations": [],
            }

        company_id = int(company_id)
        y_from, y_to = date_cls(year, 1, 1), date_cls(year, 12, 31)
        domain_year = [
            ("company_id", "=", company_id),
            ("date", ">=", y_from),
            ("date", "<=", y_to),
        ]

        s1 = s2 = s3 = 0.0
        for it in Item.sudo().search(domain_year):
            if not it.date:
                continue
            net = (it.co2_e_debit or 0.0) - (it.co2_e_credit or 0.0)
            cat = it.emission_category_id
            if not cat or not cat.scope:
                continue
            if cat.scope == "1":
                s1 += net
            elif cat.scope == "2":
                s2 += net
            elif cat.scope == "3":
                s3 += net

        total_all = s1 + s2 + s3
        total_s12 = s1 + s2

        b0, b1 = date_cls(2019, 1, 1), date_cls(2019, 12, 31)
        domain_2019 = [
            ("company_id", "=", company_id),
            ("date", ">=", b0),
            ("date", "<=", b1),
        ]
        baseline = 0.0
        for it in Item.sudo().search(domain_2019):
            if not it.date:
                continue
            baseline += (it.co2_e_debit or 0.0) - (it.co2_e_credit or 0.0)

        delta = total_all - baseline
        reduction_pct = (100.0 * delta / baseline) if baseline else 0.0

        span = 2030 - 2019
        netzero_fill_pct = (
            min(100.0, max(0.0, (year - 2019) / span * 100.0)) if span else 0.0
        )
        marker_pct = netzero_fill_pct

        company = self.env["res.company"].sudo().browse(company_id)
        company_name = company.name if company.exists() else ""

        branch_locations = self._public_branch_locations_payload(
            company_id, domain_year
        )

        return {
            "year": year,
            "company_name": company_name,
            "scope1": round(s1, 6),
            "scope2": round(s2, 6),
            "scope3": round(s3, 6),
            "total_all": round(total_all, 6),
            "total_s12": round(total_s12, 6),
            "baseline_2019": round(baseline, 6),
            "delta_vs_baseline": round(delta, 6),
            "reduction_pct": round(reduction_pct, 2),
            "netzero_fill_pct": round(netzero_fill_pct, 2),
            "marker_pct": round(marker_pct, 2),
            "has_company": True,
            "branch_locations": branch_locations,
        }

    @api.model
    def _public_partner_address_fields(self, partner):
        """JSON-friendly address + geo from ``res.partner`` (OU contact)."""
        if not partner:
            return {
                "street": "",
                "street2": "",
                "city": "",
                "state_id": False,
                "state_name": "",
                "zip": "",
                "country_id": False,
                "country_name": "",
                "latitude": None,
                "longitude": None,
            }
        lat = partner.partner_latitude
        lon = partner.partner_longitude
        return {
            "street": partner.street or "",
            "street2": partner.street2 or "",
            "city": partner.city or "",
            "state_id": partner.state_id.id if partner.state_id else False,
            "state_name": partner.state_id.name if partner.state_id else "",
            "zip": partner.zip or "",
            "country_id": partner.country_id.id if partner.country_id else False,
            "country_name": partner.country_id.name if partner.country_id else "",
            "latitude": float(lat) if lat else None,
            "longitude": float(lon) if lon else None,
        }

    @api.model
    def _public_format_address_line(self, addr):
        """Single-line address for list UI (fields from ``_public_partner_address_fields``)."""
        parts = []
        if addr.get("street"):
            parts.append(addr["street"])
        if addr.get("street2"):
            parts.append(addr["street2"])
        cityzip = " ".join(
            x for x in (addr.get("zip") or "", addr.get("city") or "") if x
        ).strip()
        if cityzip:
            parts.append(cityzip)
        if addr.get("state_name"):
            parts.append(addr["state_name"])
        if addr.get("country_name"):
            parts.append(addr["country_name"])
        return ", ".join(parts)

    @api.model
    def _public_branch_locations_payload(self, company_id, domain_year):
        """
        Per operating unit: net t CO₂e in *domain_year* (by scope) + partner address
        for map popups. Emissions are rolled up from ``ghg.emission.items`` via
        ``emission_entry_id.operating_unit_id``.
        """
        Item = self.env["ghg.emission.items"].sudo()
        cells = Item.read_group(
            domain_year,
            ["co2_e_debit:sum", "co2_e_credit:sum"],
            ["emission_entry_id", "emission_category_id"],
            lazy=False,
        )
        entry_ids = set()
        cat_ids = set()
        for row in cells:
            pair_e = row.get("emission_entry_id")
            if pair_e and isinstance(pair_e, (list, tuple)) and pair_e[0]:
                entry_ids.add(pair_e[0])
            pair_c = row.get("emission_category_id")
            if pair_c and isinstance(pair_c, (list, tuple)) and pair_c[0]:
                cat_ids.add(pair_c[0])

        entry_ou = {}
        if entry_ids:
            Entry = self.env["ghg.emission.entry"].sudo()
            for ent in Entry.browse(list(entry_ids)):
                entry_ou[ent.id] = (
                    ent.operating_unit_id.id if ent.operating_unit_id else False
                )

        cat_scope = {}
        if cat_ids:
            for cat in self.env["ghg.activity.category"].sudo().browse(list(cat_ids)):
                cat_scope[cat.id] = cat.scope or False

        ou_totals = {}
        for row in cells:
            pair_e = row.get("emission_entry_id")
            if not pair_e or not isinstance(pair_e, (list, tuple)) or not pair_e[0]:
                continue
            eid = pair_e[0]
            ou_id = entry_ou.get(eid)
            if not ou_id:
                continue
            if ou_id not in ou_totals:
                ou_totals[ou_id] = {"s1": 0.0, "s2": 0.0, "s3": 0.0, "total": 0.0}
            net = self._net_tonne(row)
            pair_c = row.get("emission_category_id")
            cid = pair_c[0] if pair_c and isinstance(pair_c, (list, tuple)) else False
            scope = cat_scope.get(cid) if cid else False
            t = ou_totals[ou_id]
            t["total"] += net
            if scope == "1":
                t["s1"] += net
            elif scope == "2":
                t["s2"] += net
            elif scope == "3":
                t["s3"] += net

        OU = self.env["operating.unit"].sudo()
        branches = OU.search([("company_id", "=", company_id)], order="code, name, id")

        rows = []
        for ou in branches:
            totals = ou_totals.get(ou.id) or {
                "s1": 0.0,
                "s2": 0.0,
                "s3": 0.0,
                "total": 0.0,
            }
            addr = self._public_partner_address_fields(ou.partner_id)
            rows.append(
                {
                    "operating_unit_id": ou.id,
                    "name": ou.name,
                    "code": ou.code,
                    "display_name": ou.display_name,
                    "tonne_scope1": round(totals["s1"], 6),
                    "tonne_scope2": round(totals["s2"], 6),
                    "tonne_scope3": round(totals["s3"], 6),
                    "tonne_total": round(totals["total"], 6),
                    "address_display": self._public_format_address_line(addr),
                    **addr,
                }
            )

        rows.sort(
            key=lambda r: (-abs(r["tonne_total"]), r.get("code") or "", r.get("name") or "")
        )
        return rows
