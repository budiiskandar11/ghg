# Part of project_ghg. See LICENSE file for full copyright and licensing details.

import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_GHG_OU_CHART_COLOR_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


class OperatingUnit(models.Model):
    _inherit = "operating.unit"

    ghg_chart_color = fields.Char(
        string="GHG KPI chart color",
        help="Optional hex color #RRGGBB for this operating unit in GHG category entry "
        "KPI charts (by operating unit bar and month × OU stacked). Leave empty to use "
        "automatic colors.",
    )

    @api.constrains("ghg_chart_color")
    def _check_ghg_chart_color(self):
        for ou in self:
            raw = (ou.ghg_chart_color or "").strip()
            if raw and not _GHG_OU_CHART_COLOR_HEX.match(raw):
                raise ValidationError(
                    _("GHG KPI chart color must be empty or a valid hex color, e.g. #22c55e.")
                )

    def ghg_dashboard_chart_color(self):
        """Normalized #rrggbb for safe inline CSS, or empty string."""
        self.ensure_one()
        v = (self.ghg_chart_color or "").strip().lower()
        return v if _GHG_OU_CHART_COLOR_HEX.match(v) else ""
