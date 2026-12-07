# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    moadian_enabled = fields.Boolean(
        related='company_id.moadian_enabled',
        readonly=False,
    )
    moadian_environment = fields.Selection(
        related='company_id.moadian_environment',
        readonly=False,
    )
    moadian_fiscal_id = fields.Char(
        related='company_id.moadian_fiscal_id',
        readonly=False,
    )
    moadian_economic_code = fields.Char(
        related='company_id.moadian_economic_code',
        readonly=False,
    )
    moadian_national_id = fields.Char(
        related='company_id.moadian_national_id',
        readonly=False,
    )
    moadian_branch_code = fields.Char(
        related='company_id.moadian_branch_code',
        readonly=False,
    )
    moadian_postal_code = fields.Char(
        related='company_id.moadian_postal_code',
        readonly=False,
    )
    moadian_private_key = fields.Text(
        related='company_id.moadian_private_key',
        readonly=False,
    )
    moadian_certificate = fields.Text(
        related='company_id.moadian_certificate',
        readonly=False,
    )
    moadian_tax_org_public_key = fields.Text(
        related='company_id.moadian_tax_org_public_key',
        readonly=False,
    )
    moadian_serial_sequence = fields.Integer(
        related='company_id.moadian_serial_sequence',
        readonly=False,
    )
    moadian_auto_inquiry = fields.Boolean(
        related='company_id.moadian_auto_inquiry',
        readonly=False,
    )
    moadian_default_inty = fields.Selection(
        related='company_id.moadian_default_inty',
        readonly=False,
    )
    moadian_default_inp = fields.Selection(
        related='company_id.moadian_default_inp',
        readonly=False,
    )

    def action_moadian_generate_test_keys(self):
        return self.company_id.action_moadian_generate_test_keys()

    def action_moadian_test_connection(self):
        return self.company_id.action_moadian_test_connection()
