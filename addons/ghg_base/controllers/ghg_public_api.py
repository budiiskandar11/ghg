# -*- coding: utf-8 -*-
"""Thin HTTP JSON for external front-ends (e.g. Next.js)."""

import json

from odoo import fields, http
from odoo.http import request


class GhgPublicApiController(http.Controller):
    def _footprint_response(self, year=None, company_id=None):
        if request.httprequest.method == "OPTIONS":
            return self._cors_preflight_response()

        try:
            y = int(year) if year is not None else fields.Date.today().year
        except (TypeError, ValueError):
            y = fields.Date.today().year
        try:
            cid = int(company_id) if company_id not in (None, "", False) else False
        except (TypeError, ValueError):
            cid = False

        data = request.env["ghg.emission.dashboard"].sudo().get_public_footprint_data(
            y, cid
        )
        payload = json.dumps(data, separators=(",", ":"))
        headers = [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Access-Control-Allow-Origin", "*"),
        ]
        return request.make_response(payload, headers=headers)

    @http.route(
        "/ghg/api/footprint.json",
        type="http",
        auth="public",
        methods=["GET", "HEAD", "OPTIONS"],
        csrf=False,
        save_session=False,
    )
    def footprint_json(self, year=None, company_id=None, **kw):
        """Return ``get_public_footprint_data`` as JSON.

        Query: ``year`` (calendar year), ``company_id`` (``res.company`` id).

        .. warning::
            For production, restrict ``company_id`` (e.g. only your website's
            company) instead of trusting arbitrary query parameters.
        """
        return self._footprint_response(year=year, company_id=company_id)

    @http.route(
        "/ghg/api/footprint",
        type="http",
        auth="public",
        methods=["GET", "HEAD", "OPTIONS"],
        csrf=False,
        save_session=False,
    )
    def footprint(self, year=None, company_id=None, **kw):
        """Same as ``footprint_json`` (path without ``.json`` for strict proxies)."""
        return self._footprint_response(year=year, company_id=company_id)

    def _cors_preflight_response(self):
        headers = [
            ("Access-Control-Allow-Origin", "*"),
            ("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS"),
            ("Access-Control-Allow-Headers", "Content-Type, Accept"),
            ("Access-Control-Max-Age", "86400"),
        ]
        return request.make_response("", headers=headers, status=204)
