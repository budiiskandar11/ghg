# -*- coding: utf-8 -*-
"""Per-category KPI extra series for ``ghg.emission.entry`` (category entry dashboard).

Add one method per category code: ``_ghg_cat_dashboard_series_<code>`` where ``code`` is the
sanitized ``ghg.activity.category`` code (digits, letters, underscore only).

Examples: ``1_2`` (vehicle type), ``3_5`` (business travel mode).

Dispatched from :meth:`ghg.emission.entry._ghg_category_dashboard_extra_series`.
"""

from collections import defaultdict

from odoo import _, api, models


class GhgEmissionEntryCategoryDashboardSeries(models.Model):
    _inherit = "ghg.emission.entry"

    @api.model
    def _ghg_cat_dashboard_series_1_2(self, category, domain):
        """Category 1.2: stacked series by vehicle type (t CO₂e per month)."""
        Entry = self.env["ghg.emission.entry"]
        Vehicle = self.env["ghg.asset.vehicle"]
        type_labels = dict(
            Vehicle._fields["vehicle_type"]._description_selection(self.env)
        )
        by_month_vtype = defaultdict(lambda: defaultdict(float))
        months = set()
        for e in Entry.search(domain):
            if not e.activity_date:
                continue
            mk = e.activity_date.strftime("%Y-%m")
            months.add(mk)
            vt = (
                e.vehicle_id.vehicle_type
                if e.vehicle_id and e.vehicle_id.vehicle_type
                else "no_vehicle"
            )
            by_month_vtype[mk][vt] += e.total_co2e_tonne or 0.0
        month_keys = sorted(months)
        vtypes = set()
        for mk in month_keys:
            vtypes.update(by_month_vtype[mk].keys())
        order = ["car", "motocycle", "dump_truck", "heavy_vehicle", "no_vehicle"]
        totals_by_vt = {
            vt: sum(by_month_vtype[m].get(vt, 0.0) for m in month_keys) for vt in vtypes
        }
        mx = max((abs(totals_by_vt[vt]) for vt in vtypes), default=0.0) or 1.0

        def _vt_sort_key(vt):
            return (order.index(vt) if vt in order else 99, vt)

        series = []
        for vt in sorted(vtypes, key=_vt_sort_key):
            if vt == "no_vehicle":
                label = _("No vehicle / type")
            else:
                label = type_labels.get(vt) or vt
            total = totals_by_vt[vt]
            series.append(
                {
                    "key": vt,
                    "label": label,
                    "total": round(total, 6),
                    "bar_pct": round(100.0 * abs(total) / mx, 2),
                    "by_month": {
                        m: round(by_month_vtype[m].get(vt, 0.0), 6) for m in month_keys
                    },
                }
            )
        return {
            "title": _("By vehicle type (category 1.2)"),
            "months": month_keys,
            "series": series,
        }

    @api.model
    def _ghg_cat_dashboard_series_3_5(self, category, domain):
        """Category 3.5 (business travel): stacked series by travel mode (t CO₂e per month)."""
        Entry = self.env["ghg.emission.entry"]
        mode_labels = dict(
            Entry._fields["business_travel_selection"]._description_selection(self.env)
        )
        by_month_mode = defaultdict(lambda: defaultdict(float))
        months = set()
        for e in Entry.search(domain):
            if not e.activity_date:
                continue
            mk = e.activity_date.strftime("%Y-%m")
            months.add(mk)
            mode = e.business_travel_selection or "unset"
            by_month_mode[mk][mode] += e.total_co2e_tonne or 0.0
        month_keys = sorted(months)
        modes = set()
        for mk in month_keys:
            modes.update(by_month_mode[mk].keys())
        order = ["train", "air_plane", "boat", "car", "unset"]
        totals_by_mode = {
            m: sum(by_month_mode[mk].get(m, 0.0) for mk in month_keys) for m in modes
        }
        mx = max((abs(totals_by_mode[m]) for m in modes), default=0.0) or 1.0

        def _mode_sort_key(m):
            return (order.index(m) if m in order else 99, m)

        series = []
        for mode in sorted(modes, key=_mode_sort_key):
            if mode == "unset":
                label = _("Mode not set")
            else:
                label = mode_labels.get(mode) or mode
            total = totals_by_mode[mode]
            series.append(
                {
                    "key": mode,
                    "label": label,
                    "total": round(total, 6),
                    "bar_pct": round(100.0 * abs(total) / mx, 2),
                    "by_month": {
                        m: round(by_month_mode[m].get(mode, 0.0), 6) for m in month_keys
                    },
                }
            )
        return {
            "title": _("By business travel mode (category 3.5)"),
            "months": month_keys,
            "series": series,
        }
