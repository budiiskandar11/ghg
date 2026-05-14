# -*- coding: utf-8 -*-

from odoo import _, api, fields, models


class GhgActivityCategory(models.Model):
    _name = "ghg.activity.category"
    _description = "GHG Activity Category (ISO 14064-1 classification)"
    _order = "section_id, sequence, name"
    # Keep legacy table name so upgrades keep existing rows and FKs.
    _table = "ghg_emission_category"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(
        required=True,
        index=True,
        help="Stable technical code for data files and reporting.",
    )
    section_id = fields.Many2one(
        "ghg.emission.section",
        string="Section",
        required=True,
        ondelete="restrict",
    )
    scope = fields.Selection(
        [
            ("1", _("Scope 1")),
            ("2", _("Scope 2")),
            ("3", _("Scope 3")),
        ],
        string="Scope",
        index=True,
        help="GHG Protocol reporting scope (1: direct; 2: imported energy; 3: other indirect). "
        "This is separate from the ISO 14064-1 inventory section above.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    show_in_menu = fields.Boolean(
        string="Show in emission hub menu",
        default=True,
        help="If enabled, this category is listed in "
        "Inventory → Emission entries by category (when a hub action exists for its code). "
        "Per-company restrictions on the company form still apply when set.",
    )
    menu_name = fields.Char(
        string="Menu name",
        translate=True,
        help="Short label shown in the emission hub sidebar. "
        "If empty, the full category name is used.",
    )
    entry_form_banner_note = fields.Text(
        string="Entry form banner note",
        translate=True,
        help="Optional short guidance shown in the blue banner on emission entry forms "
        "when this category is selected (below the category title).",
    )

    _sql_constraints = [
        (
            "ghg_emission_category_code_uniq",
            "unique(code)",
            "Category code must be unique.",
        ),
    ]

    @api.onchange("section_id")
    def _onchange_section_id_scope(self):
        """Suggest scope from ISO section when still empty."""
        for rec in self:
            if rec.scope or not rec.section_id:
                continue
            seq = rec.section_id.sequence
            if seq == 10:
                rec.scope = "1"
            elif seq == 20:
                rec.scope = "2"
            elif seq >= 30:
                rec.scope = "3"

    @api.depends("name", "code")
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.code} — {rec.name}" if rec.code else rec.name
