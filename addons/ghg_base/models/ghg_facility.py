from odoo import fields, models


class GhgFacility(models.Model):
    _name = "ghg.facility"
    _description = "GHG reporting site / facility"
    _order = "name"

    name = fields.Char(string="Name", required=True, translate=True)
    code = fields.Char(string="Code", copy=False, help="Internal code (optional).")
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    active = fields.Boolean(default=True)
