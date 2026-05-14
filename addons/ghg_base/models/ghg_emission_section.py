from odoo import fields, models


class GhgEmissionSection(models.Model):
    _name = "ghg.emission.section"
    _description = "GHG inventory report section (ISO 14064-1 grouping)"
    _order = "sequence, id"

    name = fields.Char(string="Section title", required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
