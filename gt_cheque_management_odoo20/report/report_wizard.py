# -*- coding: utf-8 -*-
##############################################################################
#
#    Cheque Report Wizard (ویزارد و چاپ گزارش چک‌ها)
#    Optimized for Odoo 20 with Multi-Company and Multi-Currency Integrity
#    License: LGPL-3
#
##############################################################################

from odoo import fields, models, _
from odoo.exceptions import UserError


class ChequeReportWizard(models.TransientModel):
    _name = 'cheque.report.wizard'
    _description = 'ویزارد گزارش چک‌ها'

    company_id = fields.Many2one('res.company', string='شرکت', required=True, default=lambda self: self.env.company)
    date_from = fields.Date(string='از تاریخ سررسید')
    date_to = fields.Date(string='تا تاریخ سررسید', default=fields.Date.context_today, required=True)
    cheq_type = fields.Selection([
        ('all', 'همه چک‌ها (دریافتی و پرداختی)'),
        ('incoming', 'چک‌های دریافتی (اسناد دریافتنی)'),
        ('outgoing', 'چک‌های پرداختی (اسناد پرداختنی)')
    ], string="نوع گزارش", default='all', required=True)
    state = fields.Selection([
        ('all', 'همه وضعیت‌ها'),
        ('draft', 'پیش‌نویس'),
        ('register', 'ثبت شده (نزد شرکت)'),
        ('deposit', 'خوابانده به حساب (بانک)'),
        ('done', 'وصول شده (پاس شده)'),
        ('transfer', 'واگذار شده (خرج چک)'),
        ('bounce', 'برگشت خورده (نکول)'),
        ('return', 'مسترد شده (عودت لاشه)'),
        ('cancel', 'ابطال شده'),
    ], string='وضعیت چک', default='all')
    payer = fields.Many2one('res.partner', string='طرف حساب مشخص', domain="[('company_id', 'in', (False, company_id))]")
    bank_name = fields.Char(string='نام بانک صادرکننده')

    def print_report(self):
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise UserError(_("تاریخ شروع سررسید نمی‌تواند از تاریخ پایان بزرگتر باشد."))

        action = self.env.ref('gt_cheque_management_odoo20.action_cheque_manage_report_document', raise_if_not_found=False) or \
                 self.env['ir.actions.report'].search([('model', '=', 'cheque.report.wizard')], limit=1)
        if not action:
            raise UserError(_("اکشن گزارش چک‌ها یافت نشد."))

        return action.report_action(self, config=False)

    def print_data(self):
        domain = [('company_id', '=', self.company_id.id)]
        if self.cheq_type and self.cheq_type != 'all':
            domain.append(('cheq_type', '=', self.cheq_type))
        if self.date_from:
            domain.append(('cheque_date', '>=', self.date_from))
        if self.date_to:
            domain.append(('cheque_date', '<=', self.date_to))
        if self.state and self.state != 'all':
            domain.append(('state', '=', self.state))
        if self.payer:
            domain.append(('payer', '=', self.payer.id))
        if self.bank_name:
            domain.append(('bank_name', 'ilike', self.bank_name.strip()))
        return self.env['cheque.manage'].search(domain, order='cheque_date asc, id asc')

    def get_currency_totals(self, cheques=None):
        """محاسبه تفکیک‌شده مبالغ بر حسب ارزهای مختلف جهت دقت کامل مالی"""
        if cheques is None:
            cheques = self.print_data()
        totals = {}
        for c in cheques:
            curr = c.company_currency_id
            totals[curr] = totals.get(curr, 0.0) + c.amount
        return totals
