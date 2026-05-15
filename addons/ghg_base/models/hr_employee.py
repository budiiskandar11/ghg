# Part of project_ghg. See LICENSE file for full copyright and licensing details.

from odoo import _, fields, models

_GHG_EMPLOYEE_TRANSPORT_SELECTION = [
    ("personal_car", _("car")),
    ("personal_motocycle", _("Motorcycle")),
    ("train", _("Train")),
    ("bus", _("Bus")),
    ("angkot", _("Angkot")),
    ("bicycle", _("Bicycle")),
    ("walking", _("Walking")),
]


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    transportype_1 = fields.Selection(
        _GHG_EMPLOYEE_TRANSPORT_SELECTION,
        string="Transportation type",
        index=True,
    )
    transportype_2 = fields.Selection(
        _GHG_EMPLOYEE_TRANSPORT_SELECTION,
        string="Transport type 2",
        index=True,
    )
    transportype_3 = fields.Selection(
        _GHG_EMPLOYEE_TRANSPORT_SELECTION,
        string="Transport type 3",
        index=True,
    )
    emision_co2e_1 = fields.Float(
        string="Emission CO2e 1 (kg CO2e)",
        digits=(16, 6),
        help="Kilograms CO2e for the primary commute / leg.",
    )
    emision_co2e_2 = fields.Float(
        string="Emission CO2e 2 (kg CO2e)",
        digits=(16, 6),
        help="Kilograms CO2e for the second leg.",
    )
    emision_co2e_3 = fields.Float(
        string="Emission CO2e 3 (kg CO2e)",
        digits=(16, 6),
        help="Kilograms CO2e for the third leg.",
    )
    operating_unit_id = fields.Many2one(
        "operating.unit",
        string="Operating unit",
        ondelete="set null",
        index=True,
        check_company=True,
    )
