from odoo import fields, models


class GhgInventoryReportWizard(models.TransientModel):
    _name = "ghg.inventory.report.wizard"
    _description = "ISO 14064-1 style GHG inventory statement (PDF)"

    company_id = fields.Many2one(
        "res.company",
        string="Reporting company",
        required=True,
        default=lambda self: self.env.company,
    )
    responsible_name = fields.Char(string="Person responsible for the report — name")
    responsible_contact = fields.Char(string="Person responsible for the report — contact")
    date_from = fields.Date(string="Reporting period from", required=True)
    date_to = fields.Date(string="Reporting period to", required=True)
    organizational_boundaries = fields.Text(
        string="Organizational boundaries",
        help="Reference or description (e.g. attach or summarize boundary document).",
    )
    reporting_boundaries = fields.Text(
        string="Reporting boundaries",
        help="Reference or description of reporting boundaries.",
    )
    facility_ids = fields.Many2many(
        "ghg.facility",
        string="Facilities",
        domain="[('company_id', '=', company_id)]",
        help="Leave empty to include all facilities of the company.",
    )

    def _empty_agg(self):
        return {
            "total_co2e_tonne": 0.0,
            "gas_co2_tonne": 0.0,
            "gas_ch4_tonne": 0.0,
            "gas_n2o_tonne": 0.0,
            "gas_hfc_tco2e": 0.0,
            "gas_pfc_tco2e": 0.0,
            "gas_sf6_tco2e": 0.0,
            "gas_nf3_tco2e": 0.0,
            "uncertainty_pct_sum": 0.0,
            "uncertainty_pct_count": 0,
            "qual_grades": [],
            "notes": [],
        }

    def _aggregate_entries(self):
        self.ensure_one()
        domain = [
            ("company_id", "=", self.company_id.id),
            ("activity_date", ">=", self.date_from),
            ("activity_date", "<=", self.date_to),
        ]
        if self.facility_ids:
            domain.append(("facility_id", "in", self.facility_ids.ids))
        entries = self.env["ghg.emission.entry"].search(domain)
        Category = self.env["ghg.activity.category"]
        grouped = {c.id: self._empty_agg() for c in Category.search([])}
        qual_rank = {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "na": 0, False: 0}

        for e in entries:
            if not e.category_id:
                continue
            cid = e.category_id.id
            if cid not in grouped:
                grouped[cid] = self._empty_agg()
            g = grouped[cid]
            g["total_co2e_tonne"] += e.total_co2e_tonne or 0.0
            g["gas_co2_tonne"] += e.gas_co2_tonne or 0.0
            g["gas_ch4_tonne"] += e.gas_ch4_tonne or 0.0
            g["gas_n2o_tonne"] += e.gas_n2o_tonne or 0.0
            g["gas_hfc_tco2e"] += e.gas_hfc_tco2e or 0.0
            g["gas_pfc_tco2e"] += e.gas_pfc_tco2e or 0.0
            g["gas_sf6_tco2e"] += e.gas_sf6_tco2e or 0.0
            g["gas_nf3_tco2e"] += e.gas_nf3_tco2e or 0.0
            g["uncertainty_pct_sum"] += e.uncertainty_quantitative_pct or 0.0
            g["uncertainty_pct_count"] += 1
            if e.uncertainty_qualitative:
                g["qual_grades"].append(e.uncertainty_qualitative)
            if e.name:
                g["notes"].append(e.name)

        for _cid, g in grouped.items():
            if g["qual_grades"]:
                worst = max(g["qual_grades"], key=lambda x: qual_rank.get(x, 0))
                g["qual_display"] = worst.upper() if worst != "na" else "N/A"
            else:
                g["qual_display"] = ""
            if g["uncertainty_pct_count"]:
                g["unc_pct_display"] = round(
                    g["uncertainty_pct_sum"] / g["uncertainty_pct_count"], 2
                )
            else:
                g["unc_pct_display"] = ""
            g["notes_display"] = "; ".join(g["notes"])[:800]
        return grouped

    def get_statement_lines(self):
        """Rows for QWeb: sections and data lines with aggregated values."""
        self.ensure_one()
        grouped = self._aggregate_entries()
        lines = []
        Section = self.env["ghg.emission.section"]
        Category = self.env["ghg.activity.category"]
        for sec in Section.search([]):
            lines.append({"type": "section", "title": sec.name})
            cats = Category.search(
                [("section_id", "=", sec.id), ("active", "=", True)],
                order="sequence, code",
            )
            for cat in cats:
                g = grouped.get(cat.id, self._empty_agg())
                lines.append(
                    {
                        "type": "row",
                        "key": cat.code,
                        "label": cat.name,
                        "notes": g.get("notes_display", ""),
                        "total": g["total_co2e_tonne"],
                        "co2": g["gas_co2_tonne"],
                        "ch4": g["gas_ch4_tonne"],
                        "n2o": g["gas_n2o_tonne"],
                        "hfc": g["gas_hfc_tco2e"],
                        "pfc": g["gas_pfc_tco2e"],
                        "sf6": g["gas_sf6_tco2e"],
                        "nf3": g["gas_nf3_tco2e"],
                        "unc_q": g.get("unc_pct_display", ""),
                        "unc_qual": g.get("qual_display", ""),
                    }
                )
        return lines

    def action_print_pdf(self):
        self.ensure_one()
        return self.env.ref("ghg_base.action_report_ghg_inventory_statement").report_action(self)
