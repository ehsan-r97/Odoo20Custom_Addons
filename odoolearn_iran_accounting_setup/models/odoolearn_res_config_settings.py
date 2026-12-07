# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import api, fields, models, _
from odoo import Command


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    company_country_id = fields.Many2one(
        'res.country',
        string='کشور اصلی شرکت (Company Country)',
        related='company_id.country_id',
        readonly=False,
        help="کشور ثبتی و اصلی شرکت جهت احراز هویت مالیاتی",
    )

    is_iran_country = fields.Boolean(
        string='آیا شرکت در ایران است؟',
        compute='_compute_is_iran_country',
    )

    @api.depends('company_id', 'company_country_id', 'account_fiscal_country_id')
    def _compute_is_iran_country(self):
        for rec in self:
            country = rec.company_country_id or rec.company_id.country_id
            rec.is_iran_country = bool(country and country.code == 'IR')

    def action_quick_set_iran(self):
        """Immediately configures the company country, fiscal country, and currency for Iran."""
        self.ensure_one()
        comp = self.company_id or self.env.company
        return comp.action_quick_set_iran_country_and_currency()

    def action_open_iran_setup_wizard(self):
        """Opens the OdooLearn Iran Accounting Setup Wizard directly from Settings."""
        self.ensure_one()
        comp = self.company_id or self.env.company
        return {
            'type': 'ir.actions.act_window',
            'name': _('ویزارد پیکربندی حسابداری ایران (OdooLearn)'),
            'res_model': 'odoolearn.iran.accounting.setup.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_company_id': comp.id},
        }
