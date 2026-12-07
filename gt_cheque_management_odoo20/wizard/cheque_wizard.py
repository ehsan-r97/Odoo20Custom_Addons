# -*- coding: utf-8 -*-
##############################################################################
#
#    Cheque Wizards (ویزاردهای وصول، خواباندن و واگذاری چک)
#    Optimized for Odoo 20 with Strict State Control & Accounting Validation
#    License: LGPL-3
#
##############################################################################

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ChequeDepositWizard(models.TransientModel):
    _name = "cheque.deposit.wizard"
    _description = "ویزارد واگذاری چک به بانک (خواباندن به حساب)"

    company_id = fields.Many2one('res.company', string='شرکت', readonly=True, default=lambda self: self.env.company)
    deposit_date = fields.Date(string='تاریخ واگذاری به بانک', default=fields.Date.context_today, required=True)
    bank_account = fields.Many2one(
        'account.account',
        string='بانک مقصد وصول (حساب جاری شرکت)',
        required=True,
        check_company=True,
        domain="[('account_type', '=', 'asset_cash')]",
        help='حساب جاری بانکی که چک را به آن واگذار نموده‌اید تا پس از وصول، وجه به آن واریز شود.'
    )
    holding_account = fields.Many2one(
        'account.account',
        string='حساب اسناد در جریان وصول (نزد بانک)',
        required=True,
        check_company=True,
        help='حساب معین اسناد در جریان وصول نزد بانک (مثلاً کد ۱۰۳۰۲۰)'
    )
    memo = fields.Char(string='شماره فیش واگذاری / یادداشت بانک')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_id = self.env.context.get('active_id')
        if active_id:
            cheque = self.env['cheque.manage'].browse(active_id).exists()
            if cheque:
                company = cheque.company_id
                cid = company.id
                res['company_id'] = cid

                if cheque.holding_account:
                    res['holding_account'] = cheque.holding_account.id
                elif company.cheque_deposite_account_id:
                    res['holding_account'] = company.cheque_deposite_account_id.id
                else:
                    holding_id = cheque._get_param_record_id([
                        f'gt_cheque_management_odoo20.deposite_account_{cid}',
                        'gt_cheque_management_odoo20.deposite_account',
                        f'gt_cheque_management.deposite_account_{cid}',
                        'gt_cheque_management.deposite_account',
                        'gt_cheque_management_odoo18.deposite_account',
                    ], 'account.account', company)
                    if holding_id:
                        res['holding_account'] = holding_id
                    else:
                        transit = self.env['account.account'].search([
                            ('company_ids', 'in', [cid]),
                            ('name', 'ilike', 'وصول'),
                        ], limit=1)
                        if transit:
                            res['holding_account'] = transit.id

                if cheque.bank_account:
                    res['bank_account'] = cheque.bank_account.id
                elif company.cheque_bank_account_id:
                    res['bank_account'] = company.cheque_bank_account_id.id
                else:
                    bank_fallback = self.env['account.account'].search([
                        ('company_ids', 'in', [cid]),
                        ('account_type', '=', 'asset_cash'),
                    ], limit=1)
                    if bank_fallback:
                        res['bank_account'] = bank_fallback.id
        return res

    def deposit_submit(self):
        active_id = self.env.context.get('active_id')
        if not active_id:
            return {'type': 'ir.actions.act_window_close'}

        cheque = self.env['cheque.manage'].browse(active_id).exists()
        if not cheque:
            return {'type': 'ir.actions.act_window_close'}

        if cheque.cheq_type != 'incoming':
            raise UserError(_("عملیات واگذاری به بانک فقط برای چک‌های دریافتی مجاز است."))
        if cheque.state != 'register':
            raise UserError(_(
                "تنها چک‌های در وضعیت «ثبت شده (نزد شرکت)» امکان خواباندن به حساب را دارند!\n"
                "وضعیت فعلی چک: «%s»"
            ) % dict(cheque._fields['state'].selection).get(cheque.state, cheque.state))

        if not self.holding_account:
            raise UserError(_("لطفاً «حساب اسناد در جریان وصول» را مشخص فرمایید."))

        if not cheque.debit_account:
            cheque.debit_account = self.env['account.account'].search([
                ('company_ids', 'in', [cheque.company_id.id]),
                ('account_type', 'in', ('asset_current', 'asset_receivable')),
                ('name', 'ilike', 'صندوق'),
            ], limit=1)
        if not cheque.debit_account:
            raise UserError(_("حساب اسناد دریافتنی نزد صندوق در این چک مشخص نشده است."))

        if self.holding_account.id == cheque.debit_account.id:
            raise UserError(_("حساب اسناد در جریان وصول نمی‌تواند با حساب اسناد نزد صندوق یکسان باشد!"))

        memo_text = f" - فیش: {self.memo}" if self.memo else ""
        debit_line = {
            'account_id': self.holding_account.id,
            'partner_id': cheque.payer.id,
            'name': f"واگذاری چک {cheque.seq_no} ({cheque.cheque_no}) به بانک جهت وصول{memo_text}",
            'debit': cheque.amount,
            'credit': 0.0,
            'date_maturity': cheque.cheque_date,
            'cheque_id': cheque.id,
        }
        credit_line = {
            'account_id': cheque.debit_account.id,
            'partner_id': cheque.payer.id,
            'name': f"خروج از اسناد نزد صندوق جهت خواباندن به حساب {cheque.seq_no} ({cheque.cheque_no})",
            'debit': 0.0,
            'credit': cheque.amount,
            'date_maturity': cheque.cheque_date,
            'cheque_id': cheque.id,
        }

        move_id = cheque._create_posted_move(
            self.deposit_date or fields.Date.today(),
            f"خواباندن چک به حساب بانک: {cheque.seq_no} ({cheque.cheque_no}){memo_text}",
            [debit_line, credit_line],
        )

        cheque.write({
            'state': 'deposit',
            'holding_account': self.holding_account.id,
            'bank_account': self.bank_account.id if self.bank_account else False,
        })
        bank_label = self.bank_account.display_name if self.bank_account else 'بانک'
        cheque.message_post(body=_(
            "چک با موفقیت به %s واگذار شد (خوابانده شد به حساب اسناد در جریان وصول)%s. سند حسابداری شماره %s صادر گردید."
        ) % (bank_label, memo_text, move_id.name))
        return {'type': 'ir.actions.act_window_close'}


class ChequeCashWizard(models.TransientModel):
    _name = "cheque.cash.wizard"
    _description = "ویزارد وصول و پاس شدن چک"

    company_id = fields.Many2one('res.company', string='شرکت', readonly=True, default=lambda self: self.env.company)
    cheque_date = fields.Date(string='تاریخ وصول / پاس شدن', default=fields.Date.context_today, required=True)
    bank_acc = fields.Many2one(
        'account.account',
        string='حساب جاری بانک / صندوق وصول',
        required=True,
        check_company=True,
        domain="[('account_type', '=', 'asset_cash')]",
    )
    memo = fields.Char(string='توضیحات و بابت وصول')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_id = self.env.context.get('active_id')
        if active_id:
            cheque = self.env['cheque.manage'].browse(active_id).exists()
            if cheque:
                res['company_id'] = cheque.company_id.id
                if cheque.bank_account:
                    res['bank_acc'] = cheque.bank_account.id
                elif cheque.company_id.cheque_bank_account_id:
                    res['bank_acc'] = cheque.company_id.cheque_bank_account_id.id
                else:
                    bank_fallback = self.env['account.account'].search([
                        ('company_ids', 'in', [cheque.company_id.id]),
                        ('account_type', '=', 'asset_cash'),
                    ], limit=1)
                    if bank_fallback:
                        res['bank_acc'] = bank_fallback.id
        return res

    def cash_submit(self):
        active_id = self.env.context.get('active_id')
        if not active_id:
            return {'type': 'ir.actions.act_window_close'}

        cheque = self.env['cheque.manage'].browse(active_id).exists()
        if not cheque:
            return {'type': 'ir.actions.act_window_close'}

        if cheque.state == 'done':
            raise UserError(_("این چک قبلاً وصول و پاس شده است و امکان وصول مجدد آن وجود ندارد!"))

        if cheque.cheq_type == 'incoming' and cheque.state not in ('register', 'deposit'):
            raise UserError(_("چک دریافتی تنها در وضعیت‌های «ثبت شده» یا «خوابانده به حساب» قابل وصول است. وضعیت فعلی: «%s»") % dict(cheque._fields['state'].selection).get(cheque.state, cheque.state))

        if cheque.cheq_type == 'outgoing' and cheque.state != 'register':
            raise UserError(_("چک پرداختی تنها در وضعیت «ثبت شده» قابل وصول و پاس شدن از حساب بانک است. وضعیت فعلی: «%s»") % dict(cheque._fields['state'].selection).get(cheque.state, cheque.state))

        if not self.bank_acc:
            raise UserError(_("لطفاً حساب جاری بانک یا صندوق مورد نظر را انتخاب نمایید."))

        memo_str = f" - {self.memo}" if self.memo else ""

        if cheque.cheq_type == 'incoming':
            source_acc = (cheque.holding_account or cheque.debit_account) if cheque.state == 'deposit' else cheque.debit_account
            if not source_acc:
                raise UserError(_("حساب مبدا اسناد چک مشخص نشده است! لطفاً در فرم چک حساب‌های مربوطه را بررسی فرمایید."))

            if self.bank_acc.id == source_acc.id:
                raise UserError(_(
                    "خطای حسابداری: حساب بانک وصول نمی‌تواند با حساب اسناد مبدا («%s») یکسان باشد!\n"
                    "در هنگام وصول چک، مبلغ باید از حساب اسناد کسر شده و به حساب جاری بانک واریز گردد."
                ) % source_acc.display_name)

            debit_line = {
                'account_id': self.bank_acc.id,
                'partner_id': cheque.payer.id,
                'name': f"وصول چک {cheque.seq_no} ({cheque.cheque_no}) - واریز به بانک{memo_str}",
                'debit': cheque.amount,
                'credit': 0.0,
                'date_maturity': self.cheque_date,
                'cheque_id': cheque.id,
            }
            credit_line = {
                'account_id': source_acc.id,
                'partner_id': cheque.payer.id,
                'name': f"وصول چک {cheque.seq_no} ({cheque.cheque_no}) - تسویه اسناد{memo_str}",
                'debit': 0.0,
                'credit': cheque.amount,
                'date_maturity': self.cheque_date,
                'cheque_id': cheque.id,
            }
        else:
            if not cheque.credit_account:
                raise UserError(_("حساب اسناد پرداختنی در این چک مشخص نشده است."))

            if self.bank_acc.id == cheque.credit_account.id:
                raise UserError(_("حساب بانک پرداخت‌کننده نمی‌تواند با حساب اسناد پرداختنی یکسان باشد!"))

            debit_line = {
                'account_id': cheque.credit_account.id,
                'partner_id': cheque.payer.id,
                'name': f"پاس شدن چک پرداختی {cheque.seq_no} ({cheque.cheque_no}) - تسویه اسناد پرداختنی{memo_str}",
                'debit': cheque.amount,
                'credit': 0.0,
                'date_maturity': self.cheque_date,
                'cheque_id': cheque.id,
            }
            credit_line = {
                'account_id': self.bank_acc.id,
                'partner_id': cheque.payer.id,
                'name': f"پاس شدن چک پرداختی {cheque.seq_no} ({cheque.cheque_no}) - کسر وجه از بانک{memo_str}",
                'debit': 0.0,
                'credit': cheque.amount,
                'date_maturity': self.cheque_date,
                'cheque_id': cheque.id,
            }

        move_id = cheque._create_posted_move(
            self.cheque_date or fields.Date.today(),
            f"وصول چک: {cheque.seq_no} ({cheque.cheque_no}){memo_str}",
            [debit_line, credit_line],
        )

        cheque.write({
            'cashed_date': self.cheque_date,
            'bank_account': self.bank_acc.id,
            'state': 'done'
        })
        cheque.message_post(body=_("چک با موفقیت وصول/پاس شد و وجه آن در حساب جاری بانک ثبت گردید. سند حسابداری شماره %s ثبت شد.") % move_id.name)
        return {'type': 'ir.actions.act_window_close'}


class ChequeTransferWizard(models.TransientModel):
    _name = "cheque.transfer.wizard"
    _description = "ویزارد واگذاری و خرج کردن چک به شخص ثالث"

    company_id = fields.Many2one('res.company', string='شرکت', readonly=True, default=lambda self: self.env.company)
    transfer_date = fields.Date(string='تاریخ واگذاری / خرج چک', default=fields.Date.context_today, required=True)
    contact = fields.Many2one('res.partner', string='واگذار شده به (شخص ثالث / تامین‌کننده)', required=True, check_company=True)
    account_id = fields.Many2one('account.account', string='حساب بدهکار (حساب بستانکاران طرف حساب جدید)', check_company=True)
    memo = fields.Char(string='بابت واگذاری / ظهرنویسی')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_id = self.env.context.get('active_id')
        if active_id:
            cheque = self.env['cheque.manage'].browse(active_id).exists()
            if cheque:
                res['company_id'] = cheque.company_id.id
        return res

    @api.onchange('contact')
    def onchange_contact(self):
        if self.contact:
            company = self.company_id or self.env.company
            pay_acc = self.contact.with_company(company).property_account_payable_id
            if pay_acc:
                self.account_id = pay_acc.id

    def transfer_submit(self):
        active_id = self.env.context.get('active_id')
        if not active_id:
            return {'type': 'ir.actions.act_window_close'}

        cheque = self.env['cheque.manage'].browse(active_id).exists()
        if not cheque:
            return {'type': 'ir.actions.act_window_close'}

        if cheque.cheq_type != 'incoming':
            raise UserError(_("واگذاری و خرج چک تنها برای چک‌های دریافتی مجاز است."))

        if cheque.state not in ('register', 'deposit'):
            raise UserError(_(
                "تنها چک‌های دریافتی در وضعیت «ثبت شده» یا «خوابانده به حساب» امکان واگذاری دارند!\n"
                "وضعیت فعلی چک: «%s»"
            ) % dict(cheque._fields['state'].selection).get(cheque.state, cheque.state))

        if not self.contact:
            raise UserError(_("لطفاً طرف حساب شخص ثالث را مشخص فرمایید."))

        account = self.account_id
        if not account:
            account = cheque._get_partner_account(self.contact, 'liability_payable')

        source_acc = (cheque.holding_account or cheque.debit_account) if cheque.state == 'deposit' else cheque.debit_account
        if not source_acc:
            raise UserError(_("حساب مبدا اسناد چک مشخص نشده است."))

        if account.id == source_acc.id:
            raise UserError(_("حساب بدهکار نمی‌تواند با حساب اسناد مبدا یکسان باشد."))

        memo_str = f" - بابت: {self.memo}" if self.memo else ""
        debit_line = {
            'account_id': account.id,
            'partner_id': self.contact.id,
            'name': f"واگذاری چک {cheque.seq_no} ({cheque.cheque_no}) به {self.contact.name}{memo_str}",
            'debit': cheque.amount,
            'credit': 0.0,
            'date_maturity': self.transfer_date,
            'cheque_id': cheque.id,
        }
        credit_line = {
            'account_id': source_acc.id,
            'partner_id': cheque.payer.id,
            'name': f"خروج چک {cheque.seq_no} ({cheque.cheque_no}) از اسناد شرکت بابت واگذاری به {self.contact.name}{memo_str}",
            'debit': 0.0,
            'credit': cheque.amount,
            'date_maturity': self.transfer_date,
            'cheque_id': cheque.id,
        }

        move_id = cheque._create_posted_move(
            self.transfer_date or fields.Date.today(),
            f"واگذاری چک: {cheque.seq_no} ({cheque.cheque_no}) به {self.contact.name}{memo_str}",
            [debit_line, credit_line],
        )

        cheque.write({
            'state': 'transfer',
            'transferred_to': self.contact.id,
            'transfer_date': self.transfer_date,
        })
        cheque.message_post(body=_("چک به %s واگذار (خرج) شد%s. سند حسابداری شماره %s ثبت گردید.") % (self.contact.name, memo_str, move_id.name))
        return {'type': 'ir.actions.act_window_close'}


class ChequeOutgoingWizard(models.TransientModel):
    _name = "cheque.outgoing.wizard"
    _description = "ویزارد پاس شدن چک پرداختی (سازگاری)"
    _inherit = "cheque.cash.wizard"

    def cash_out_submit(self):
        return self.cash_submit()
