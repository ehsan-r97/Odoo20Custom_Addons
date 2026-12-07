# -*- coding: utf-8 -*-
##############################################################################
#
#    Cheque Management Settings (تنظیمات چندشرکتی حسابداری چک)
#    Optimized for Odoo 20
#
##############################################################################

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    cheque_debit_inc_account_id = fields.Many2one(
        'account.account',
        string='حساب پیش‌فرض اسناد دریافتنی (صندوق)',
        domain="[('account_type', 'in', ('asset_current', 'asset_receivable'))]"
    )
    cheque_credit_out_account_id = fields.Many2one(
        'account.account',
        string='حساب پیش‌فرض اسناد پرداختنی (صادره)',
        domain="[('account_type', 'in', ('liability_current', 'liability_payable'))]"
    )
    cheque_deposite_account_id = fields.Many2one(
        'account.account',
        string='حساب پیش‌فرض اسناد در جریان وصول (بانک)',
        domain="[('account_type', 'in', ('asset_current', 'asset_receivable'))]"
    )
    cheque_bank_account_id = fields.Many2one(
        'account.account',
        string='حساب جاری بانک پیش‌فرض',
        domain="[('account_type', '=', 'asset_cash')]"
    )
    cheque_journal_id = fields.Many2one(
        'account.journal',
        string='دفتر روزنامه پیش‌فرض عملیات چک',
        domain="[('type', 'in', ('general', 'bank', 'cash'))]"
    )


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    debit_inc_account = fields.Many2one(
        'account.account',
        related='company_id.cheque_debit_inc_account_id',
        readonly=False,
        check_company=True,
        string='حساب پیش‌فرض اسناد دریافتنی (نزد صندوق)'
    )
    credit_out_account = fields.Many2one(
        'account.account',
        related='company_id.cheque_credit_out_account_id',
        readonly=False,
        check_company=True,
        string='حساب پیش‌فرض اسناد پرداختنی (چک‌های صادره)'
    )
    deposite_account = fields.Many2one(
        'account.account',
        related='company_id.cheque_deposite_account_id',
        readonly=False,
        check_company=True,
        string='حساب پیش‌فرض اسناد در جریان وصول (نزد بانک)'
    )
    bank_account_id = fields.Many2one(
        'account.account',
        related='company_id.cheque_bank_account_id',
        readonly=False,
        check_company=True,
        string='حساب جاری بانک پیش‌فرض'
    )
    journal_id = fields.Many2one(
        'account.journal',
        related='company_id.cheque_journal_id',
        readonly=False,
        check_company=True,
        string='دفتر روزنامه پیش‌فرض عملیات چک'
    )

    def set_values(self):
        super().set_values()
        params = self.env['ir.config_parameter'].sudo()
        cid = self.company_id.id if self.company_id else self.env.company.id
        vals_map = {
            'debit_inc_account': self.debit_inc_account.id or False,
            'credit_out_account': self.credit_out_account.id or False,
            'deposite_account': self.deposite_account.id or False,
            'bank_account_id': self.bank_account_id.id or False,
            'journal_id': self.journal_id.id or False,
        }
        for key, val in vals_map.items():
            params.set_int(f'gt_cheque_management_odoo20.{key}_{cid}', val)
            params.set_int(f'gt_cheque_management_odoo20.{key}', val)
