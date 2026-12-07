# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import api, fields, models, _


class OdooLearnIranAccountingLog(models.Model):
    _name = 'odoolearn.iran.accounting.log'
    _description = 'OdooLearn Iran Accounting Setup Execution Log'
    _order = 'execution_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(string='Log Reference', required=True, readonly=True, default=lambda self: _('Setup Execution'))
    execution_date = fields.Datetime(string='Execution Date', default=fields.Datetime.now, readonly=True, required=True)
    user_id = fields.Many2one('res.users', string='Executed By', default=lambda self: self.env.user, readonly=True, required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, readonly=True, required=True)

    state = fields.Selection([
        ('success', 'موفق / Success'),
        ('warning', 'همراه با هشدار / Warning'),
        ('failed', 'ناموفق / Failed'),
    ], string='Status', default='success', readonly=True, required=True)

    action_type = fields.Selection([
        ('full_setup', 'پیکربندی جامع / Full Setup'),
        ('partial_setup', 'پیکربندی انتخابی / Partial Setup'),
        ('reconfigure', 'بازپیکربندی / Reconfiguration'),
        ('diagnosis', 'بررسی تشخیصی / Diagnostic Check'),
    ], string='Action Type', default='full_setup', readonly=True)

    accounts_created_count = fields.Integer(string='حساب‌های ایجاد شده', default=0, readonly=True)
    accounts_reused_count = fields.Integer(string='حساب‌های منطبق و حفظ شده', default=0, readonly=True)
    journals_created_count = fields.Integer(string='ژورنال‌های ایجاد شده', default=0, readonly=True)
    taxes_created_count = fields.Integer(string='مالیات‌های ایجاد شده', default=0, readonly=True)
    fiscal_positions_created_count = fields.Integer(string='Fiscal Positions ایجاد شده', default=0, readonly=True)
    payment_terms_created_count = fields.Integer(string='شروط پرداخت ایجاد شده', default=0, readonly=True)

    summary = fields.Text(string='خلاصه عملیات', readonly=True)
    details = fields.Html(string='جزئیات فرآیند و لاگ اجرایی', readonly=True)
    log_details = fields.Text(string='متن گزارش لاگ', readonly=True)


class LegacyIranAccountingLog(models.Model):
    """Compatibility alias for iran.accounting.log"""
    _name = 'iran.accounting.log'
    _inherit = 'odoolearn.iran.accounting.log'
    _description = 'Legacy Iran Accounting Log Alias'
