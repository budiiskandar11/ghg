# -*- coding: utf-8 -*-

import json

from markupsafe import Markup

from odoo import fields, http
from odoo.http import request


def _fmt2(v):
    return f"{float(v or 0):.2f}"


class GhgPublicCarbonController(http.Controller):
    @http.route(
        "/ghg/ringkasan-karbon",
        type="http",
        auth="public",
        website=True,
        sitemap=True,
    )
    def public_carbon_dashboard(self, year=None, **kwargs):
        website = request.website
        company = website.company_id
        cy = fields.Date.today().year
        try:
            y = int(year) if year is not None else cy
        except (TypeError, ValueError):
            y = cy
        y = max(2000, min(2100, y))

        year_options = [cy - i for i in range(6)]

        dash = request.env["ghg.emission.dashboard"].sudo()
        data = dash.get_public_footprint_data(y, company_id=company.id if company else False)

        branches = data.get("branch_locations") or []
        data["branch_map_json"] = Markup(
            json.dumps(branches).replace("<", "\\u003c")
        )

        data["fmt_total_s12"] = _fmt2(data["total_s12"])
        data["fmt_scope1"] = _fmt2(data["scope1"])
        data["fmt_scope2"] = _fmt2(data["scope2"])
        data["fmt_scope3"] = _fmt2(data["scope3"])

        delta = float(data.get("delta_vs_baseline") or 0)
        if abs(delta) >= 1_000_000:
            sign = "+" if delta > 0 else ""
            data["fmt_delta"] = f"{sign}{delta / 1e6:.2f} Mt t CO₂e"
        else:
            data["fmt_delta"] = f"{delta:+.2f} t CO₂e"

        if data.get("baseline_2019"):
            data["fmt_reduction_pct"] = f"{float(data['reduction_pct']):+.2f}%"
        else:
            data["fmt_reduction_pct"] = "—"

        qctx = {
            "website": website,
            "year": y,
            "year_options": year_options,
            "company_name": data.get("company_name") or (company.name if company else ""),
            **data,
        }
        return request.render("ghg_website.public_carbon_dashboard_dynamic", qctx)
