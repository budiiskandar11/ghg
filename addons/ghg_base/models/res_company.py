# -*- coding: utf-8 -*-

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    ghg_emission_hub_category_ids = fields.Many2many(
        "ghg.activity.category",
        "res_company_ghg_emission_hub_category_rel",
        "company_id",
        "category_id",
        string="Emission hub categories",
        help="Optional extra filter for the emission hub: when set, only these categories "
        "are offered among those that also have 'Show in emission hub menu' enabled on the category.",
    )
