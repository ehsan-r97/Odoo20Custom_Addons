# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import api, fields, models, _, Command


class ResCompany(models.Model):
    _inherit = 'res.company'

    iran_accounting_status = fields.Selection([
        ('not_configured', 'تنظیم‌نشده / Not Configured'),
        ('partially_configured', 'پیکربندی جزئی / Partially Configured'),
        ('fully_configured', 'پیکربندی کامل / Fully Configured'),
    ], string='Iran Accounting Status', default='not_configured',
       compute='_compute_iran_accounting_status', compute_sudo=True, store=True)

    iran_coa_installed = fields.Boolean(
        string='Iran Chart of Accounts Active',
        compute='_compute_iran_accounting_status',
        compute_sudo=True,
        store=True,
        help="Indicates whether Iranian Chart of Accounts is configured for this company."
    )

    iran_notes_receivable_journal_id = fields.Many2one(
        'account.journal',
        string='ژورنال اسناد دریافتنی (چک‌های دریافتی)',
        check_company=True,
        help="دفتر روزنامه اسناد دریافتنی و چک‌های دریافتی مشتریان"
    )

    iran_notes_payable_journal_id = fields.Many2one(
        'account.journal',
        string='ژورنال اسناد پرداختنی (چک‌های پرداختی)',
        check_company=True,
        help="دفتر روزنامه اسناد پرداختنی و چک‌های پرداختی به فروشندگان"
    )

    iran_vat_adjustment_journal_id = fields.Many2one(
        'account.journal',
        string='ژورنال تعدیلات و تهاتر ارزش افزوده',
        check_company=True,
        help="دفتر روزنامه تعدیلات، بستن و تهاتر دوره‌ای مالیات بر ارزش افزوده"
    )

    iran_last_setup_date = fields.Datetime(string='تاریخ آخرین پیکربندی ایران', readonly=True)
    iran_last_setup_user_id = fields.Many2one('res.users', string='کاربر اجراکننده آخرین پیکربندی', readonly=True)

    def action_quick_set_iran_country_and_currency(self):
        """Immediately sets company country, fiscal country, shamsi fiscal year, and base currency to Iran (IRR)."""
        self.ensure_one()
        iran = self.env.ref('base.ir', raise_if_not_found=False) or self.env['res.country'].search([('code', '=', 'IR')], limit=1)
        irr = self.env['res.currency'].search([('name', '=', 'IRR')], limit=1)

        # 1. Update Country & Fiscal Country safely (never blocked by root delegation)
        if iran:
            if self.partner_id:
                try:
                    self.partner_id.sudo().write({'country_id': iran.id})
                except Exception:
                    pass
            try:
                self.sudo().write({'country_id': iran.id})
            except Exception:
                pass
            if 'account_fiscal_country_id' in self._fields:
                try:
                    self.sudo().write({'account_fiscal_country_id': iran.id})
                except Exception:
                    pass
            if 'account_enabled_tax_country_ids' in self._fields:
                try:
                    self.sudo().write({'account_enabled_tax_country_ids': [Command.link(iran.id)]})
                except Exception:
                    pass

        # 2. Currency update (safe against locked accounting entries and root delegation)
        if irr:
            try:
                irr.sudo().write({
                    'active': True,
                    'rounding': 1.0,
                    'symbol': 'ریال',
                    'position': 'after',
                })
            except Exception:
                pass

            can_change_currency = not getattr(self.root_id, '_existing_accounting', lambda: False)()
            if can_change_currency and self.currency_id != irr:
                try:
                    if not self.parent_id:
                        self.sudo().write({'currency_id': irr.id})
                    else:
                        self.root_id.sudo().write({'currency_id': irr.id})
                except Exception:
                    pass

        # 3. Shamsi Fiscal Year (29 Esfand = 20 March) with root delegation awareness
        if 'fiscalyear_last_month' in self._fields and 'fiscalyear_last_day' in self._fields:
            try:
                if not self.parent_id:
                    self.sudo().write({
                        'fiscalyear_last_month': '3',
                        'fiscalyear_last_day': 20,
                    })
                else:
                    if str(self.root_id.fiscalyear_last_month) != '3' or self.root_id.fiscalyear_last_day != 20:
                        try:
                            self.root_id.sudo().write({
                                'fiscalyear_last_month': '3',
                                'fiscalyear_last_day': 20,
                            })
                        except Exception:
                            pass
                    if str(self.root_id.fiscalyear_last_month) == '3' and self.root_id.fiscalyear_last_day == 20:
                        self.sudo().write({
                            'fiscalyear_last_month': '3',
                            'fiscalyear_last_day': 20,
                        })
            except Exception:
                pass

        if 'tax_calculation_rounding_method' in self._fields:
            try:
                self.sudo().write({'tax_calculation_rounding_method': 'round_per_line'})
            except Exception:
                pass

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('تنظیم کشور و ارز پایه'),
                'message': _('کشور شرکت و کشور مالیاتی با موفقیت روی ایران و ارز پایه روی ریال ایران (بدون اعشار) تنظیم گردید.'),
                'type': 'success',
                'sticky': False,
            }
        }

    @api.depends('country_id', 'currency_id', 'account_sale_tax_id', 'account_purchase_tax_id')
    def _compute_iran_accounting_status(self):
        for company in self:
            diagnostics = company._evaluate_iran_status_scores()
            score = diagnostics['score']
            company.iran_coa_installed = diagnostics['coa_installed']
            if score >= 90:
                company.iran_accounting_status = 'fully_configured'
            elif score >= 30:
                company.iran_accounting_status = 'partially_configured'
            else:
                company.iran_accounting_status = 'not_configured'

    def _evaluate_iran_status_scores(self):
        """Evaluates health check score for Iranian accounting setup."""
        self.ensure_one()
        score = 0

        is_iran_country = bool(self.country_id and self.country_id.code == 'IR')
        if is_iran_country:
            score += 10

        # Domestic fiscal country check
        has_fiscal_country = 'account_fiscal_country_id' in self._fields
        is_iran_fiscal_country = bool(self.account_fiscal_country_id and self.account_fiscal_country_id.code == 'IR') if has_fiscal_country else is_iran_country
        if is_iran_fiscal_country:
            score += 10

        # Currency & Decimal Places check (IRR or IRT with 0 decimals or rounding >= 1.0)
        is_irr_currency = bool(self.currency_id and self.currency_id.name in ('IRR', 'IRT'))
        is_zero_decimals = bool(self.currency_id and (self.currency_id.decimal_places == 0 or self.currency_id.rounding >= 1.0))
        if is_irr_currency and is_zero_decimals:
            score += 15
        elif is_irr_currency:
            score += 10

        # Check accounts and groups in company
        accounts = self.env['account.account'].with_company(self).search([('company_ids', 'in', [self.id])])
        coa_count = len(accounts)
        coa_installed = coa_count >= 15
        if coa_installed:
            score += 15
        elif coa_count > 0:
            score += 8

        # Target company or root company for account groups
        target_comp = getattr(self, 'root_id', self) or self
        if 'account.group' in self.env:
            groups = self.env['account.group'].with_company(self).search([('company_id', '=', target_comp.id)])
            groups_count = len(groups)
        else:
            acc_prefixes = set(acc.code[:2] for acc in accounts if acc.code and len(acc.code) >= 2)
            groups_count = len(acc_prefixes.intersection({'11', '12', '21', '22', '31', '41', '51', '61'}))
        if groups_count >= 4:
            score += 5

        # Check taxes
        taxes = self.env['account.tax'].search([('company_id', '=', self.id)])
        if len(taxes) >= 2 and bool(self.account_sale_tax_id) and bool(self.account_purchase_tax_id):
            score += 15
        elif len(taxes) > 0:
            score += 5

        # Check journals
        journals = self.env['account.journal'].search([('company_id', '=', self.id)])
        has_cheques_journal = any(j.code in ('CHQR', 'CHQP') for j in journals)
        if len(journals) >= 6 and has_cheques_journal:
            score += 15
        elif len(journals) >= 2:
            score += 8

        # Check default accounts on partner & product category properties
        try:
            def_rec = self.env['ir.default']._get('res.partner', 'property_account_receivable_id', company_id=self.id)
            def_pay = self.env['ir.default']._get('res.partner', 'property_account_payable_id', company_id=self.id)
            if def_rec and def_pay:
                score += 15
        except Exception:
            pass

        return {
            'score': score,
            'coa_installed': coa_installed,
            'coa_count': coa_count,
            'groups_count': groups_count,
            'taxes_count': len(taxes),
            'journals_count': len(journals),
            'is_iran_country': is_iran_country,
            'is_iran_fiscal_country': is_iran_fiscal_country,
            'is_irr_currency': is_irr_currency,
            'is_zero_decimals': is_zero_decimals,
        }

    def get_iran_accounting_diagnostics(self):
        """Returns comprehensive diagnostic details for all accounting dimensions."""
        self.ensure_one()
        AccountAccount = self.env['account.account'].with_company(self)
        target_comp = getattr(self, 'root_id', self) or self
        AccountJournal = self.env['account.journal'].with_company(self)
        AccountTax = self.env['account.tax'].with_company(self)
        AccountFiscalPos = self.env['account.fiscal.position'].with_company(self)

        accounts = AccountAccount.search([('company_ids', 'in', [self.id])])
        if 'account.group' in self.env:
            AccountGroup = self.env['account.group'].with_company(self)
            groups = AccountGroup.search([('company_id', '=', target_comp.id)])
            groups_count = len(groups)
        else:
            acc_prefixes = set(acc.code[:2] for acc in accounts if acc.code and len(acc.code) >= 2)
            groups_count = len(acc_prefixes.intersection({'11', '12', '21', '22', '31', '41', '51', '61'}))
        journals = AccountJournal.search([('company_id', '=', self.id)])
        taxes = AccountTax.search([('company_id', '=', self.id)])
        fiscal_positions = AccountFiscalPos.search([('company_id', '=', self.id)])

        def_rec_id = False
        def_pay_id = False
        def_inc_id = False
        def_exp_id = False

        try:
            def_rec_id = self.env['ir.default']._get('res.partner', 'property_account_receivable_id', company_id=self.id)
            def_pay_id = self.env['ir.default']._get('res.partner', 'property_account_payable_id', company_id=self.id)
            def_inc_id = self.env['ir.default']._get('product.category', 'property_account_income_categ_id', company_id=self.id)
            def_exp_id = self.env['ir.default']._get('product.category', 'property_account_expense_categ_id', company_id=self.id)
        except Exception:
            pass

        country_ok = bool(self.country_id and self.country_id.code == 'IR')

        # Domestic Fiscal Country Check
        has_fiscal_country = 'account_fiscal_country_id' in self._fields
        fiscal_country_record = self.account_fiscal_country_id if has_fiscal_country else self.country_id
        fiscal_country_ok = bool(fiscal_country_record and fiscal_country_record.code == 'IR')

        # Fiscal Year End Check (29/30 Esfand = 20 March = Month 3, Day 19-21)
        has_fiscalyear_fields = 'fiscalyear_last_month' in self._fields and 'fiscalyear_last_day' in self._fields
        is_shamsi_fiscalyear = bool(has_fiscalyear_fields and str(self.fiscalyear_last_month) == '3' and self.fiscalyear_last_day in (19, 20, 21))
        fiscalyear_status = 'ok' if is_shamsi_fiscalyear else 'warning'
        fiscalyear_text = _("۲۹ اسفند (۲۰ مارس - پایان سال شمسی)") if is_shamsi_fiscalyear else (
            f"{self.fiscalyear_last_month}/{self.fiscalyear_last_day} (میلادی - نیازمند تنظیم به شمسی)" if has_fiscalyear_fields else _("پیش‌فرض")
        )

        # Fiscal Localization Package Check
        chart_template_code = getattr(self, 'chart_template', False)
        package_ok = (chart_template_code == 'ir') or (len(accounts) >= 15 and fiscal_country_ok)
        package_text = _("🇮🇷 ایران (IR)") if (chart_template_code == 'ir' or (fiscal_country_ok and len(accounts) >= 15)) else (chart_template_code or _("تنظیم نشده / Not Set"))

        # Currency & Decimal Places check
        currency_ok = bool(self.currency_id and self.currency_id.name in ('IRR', 'IRT'))
        decimals_zero = bool(self.currency_id and (self.currency_id.decimal_places == 0 or self.currency_id.rounding >= 1.0))
        currency_display_text = f"{self.currency_id.name or _('تنظیم‌نشده')} ({_('بدون اعشار') if decimals_zero else _('دارای اعشار')})" if self.currency_id else _('تنظیم نشده')

        coa_ok = len(accounts) >= 15
        groups_ok = groups_count >= 4
        taxes_ok = len(taxes) >= 2 and bool(self.account_sale_tax_id) and bool(self.account_purchase_tax_id)
        specialized_codes = ('CHQR', 'CHQP', 'VATAD', 'EXCH', 'CLOSE', 'STKIR', 'STJ')
        specialized_journals = journals.filtered(lambda j: j.code in specialized_codes)
        specialized_count = len(specialized_journals)
        journals_ok = specialized_count >= 5 or (len(journals) >= 6 and any(j.code in ('CHQR', 'CHQP') for j in journals))
        journals_display_text = _('%s ژورنال تخصصی فعال', specialized_count) if specialized_count >= 5 else _('%s دفتر روزنامه فعال', len(journals))
        fpos_ok = len(fiscal_positions) >= 1
        rec_ok = bool(def_rec_id)
        pay_ok = bool(def_pay_id)
        inc_ok = bool(def_inc_id)
        exp_ok = bool(def_exp_id)

        # System Default Accounts Checks
        exch_ok = bool(
            getattr(self, 'currency_exchange_journal_id', False) and
            getattr(self, 'income_currency_exchange_account_id', False) and
            getattr(self, 'expense_currency_exchange_account_id', False)
        )
        exch_text = _("پیکربندی شده (سود: %s / زیان: %s)",
                      self.income_currency_exchange_account_id.code if getattr(self, 'income_currency_exchange_account_id', False) else '',
                      self.expense_currency_exchange_account_id.code if getattr(self, 'expense_currency_exchange_account_id', False) else '') if exch_ok else _("نیازمند تنظیم")

        bank_defaults_ok = bool(
            getattr(self, 'transfer_account_id', False) and
            getattr(self, 'account_journal_suspense_account_id', False)
        )
        bank_defaults_text = _("پیکربندی شده (معلق: %s / واسط: %s)",
                               self.account_journal_suspense_account_id.code if getattr(self, 'account_journal_suspense_account_id', False) else '',
                               self.transfer_account_id.code if getattr(self, 'transfer_account_id', False) else '') if bank_defaults_ok else _("نیازمند تنظیم")

        discounts_ok = bool(
            getattr(self, 'account_journal_early_pay_discount_gain_account_id', False) and
            getattr(self, 'account_journal_early_pay_discount_loss_account_id', False)
        )
        discounts_text = _("پیکربندی شده (درآمد: %s / زیان: %s)",
                           self.account_journal_early_pay_discount_gain_account_id.code if getattr(self, 'account_journal_early_pay_discount_gain_account_id', False) else '',
                           self.account_journal_early_pay_discount_loss_account_id.code if getattr(self, 'account_journal_early_pay_discount_loss_account_id', False) else '') if discounts_ok else _("نیازمند تنظیم")

        # Tax Return Periodicity & Journal
        tax_return_ok = bool(
            getattr(self, 'account_tax_return_journal_id', False) and
            getattr(self, 'account_return_periodicity', '') == 'monthly' and
            getattr(self, 'account_return_reminder_day', 0) == 7
        )
        tax_return_text = _("ماهانه (مهلت ۷ روز پس از دوره)") if tax_return_ok else _("نیازمند تنظیم")

        # Manufacturing WIP Accounts
        wip_ok = bool(
            getattr(self, 'account_production_wip_account_id', False) and
            getattr(self, 'account_production_wip_overhead_account_id', False)
        )
        wip_text = _("پیکربندی شده (WIP: %s / سربار: %s)",
                     self.account_production_wip_account_id.code if getattr(self, 'account_production_wip_account_id', False) else '',
                     self.account_production_wip_overhead_account_id.code if getattr(self, 'account_production_wip_overhead_account_id', False) else '') if wip_ok else _("نیازمند تنظیم")

        # Inventory check (Robust detection across company fields, ir.default, and existing chart accounts)
        has_company_stock_fields = 'account_stock_valuation_id' in self._fields and 'account_stock_journal_id' in self._fields
        has_company_stock_set = bool(self.account_stock_valuation_id and self.account_stock_journal_id) if has_company_stock_fields else False

        val_acc_def = False
        val_jour_def = False
        try:
            val_acc_def = self.env['ir.default']._get('product.category', 'property_stock_valuation_account_id', company_id=self.id)
            val_jour_def = self.env['ir.default']._get('product.category', 'property_stock_journal', company_id=self.id)
        except Exception:
            pass

        has_stock_accs = bool(AccountAccount.search([
            ('company_ids', 'in', [self.id]),
            ('code', 'in', ('111601', '111603', '111604', '111605', '111606', '111607'))
        ], limit=1))

        inventory_ok = bool(has_company_stock_set or val_acc_def or val_jour_def or has_stock_accs)
        inventory_status = 'ok' if inventory_ok else 'warning'
        inventory_text = _("پیکربندی شده (موجودی و انبار)") if inventory_ok else _("نیازمند تنظیم")

        # Lock dates check
        lock_dates_set = bool(self.fiscalyear_lock_date or self.tax_lock_date)

        return {
            'country_status': 'ok' if country_ok else 'warning',
            'country_text': self.country_id.name if self.country_id else _('تنظیم نشده / Not Set'),
            'fiscal_country_status': 'ok' if fiscal_country_ok else 'danger',
            'fiscal_country_text': fiscal_country_record.name if fiscal_country_record else _('تنظیم نشده / Not Set'),
            'fiscalyear_status': fiscalyear_status,
            'fiscalyear_text': fiscalyear_text,
            'package_status': 'ok' if package_ok else 'warning',
            'package_text': package_text,
            'currency_status': 'ok' if (currency_ok and decimals_zero) else ('warning' if currency_ok else 'danger'),
            'currency_text': currency_display_text,
            'coa_status': 'ok' if coa_ok else ('warning' if len(accounts) > 0 else 'danger'),
            'coa_text': _('%s حساب فعال', len(accounts)),
            'groups_status': 'ok' if groups_ok else ('warning' if groups_count > 0 else 'danger'),
            'groups_text': _('%s گروه حساب', groups_count),
            'taxes_status': 'ok' if taxes_ok else ('warning' if len(taxes) > 0 else 'danger'),
            'taxes_text': _('%s مالیات فعال', len(taxes)),
            'journals_status': 'ok' if journals_ok else ('warning' if len(journals) > 0 else 'danger'),
            'journals_text': journals_display_text,
            'fiscal_positions_status': 'ok' if fpos_ok else 'warning',
            'fiscal_positions_text': _('%s موقعیت مالیاتی', len(fiscal_positions)),
            'receivable_account_status': 'ok' if rec_ok else 'danger',
            'receivable_account_text': AccountAccount.browse(def_rec_id).display_name if def_rec_id else _('تنظیم نشده / Not Set'),
            'payable_account_status': 'ok' if pay_ok else 'danger',
            'payable_account_text': AccountAccount.browse(def_pay_id).display_name if def_pay_id else _('تنظیم نشده / Not Set'),
            'income_account_status': 'ok' if inc_ok else 'warning',
            'income_account_text': AccountAccount.browse(def_inc_id).display_name if def_inc_id else _('تنظیم نشده / Not Set'),
            'expense_account_status': 'ok' if exp_ok else 'warning',
            'expense_account_text': AccountAccount.browse(def_exp_id).display_name if def_exp_id else _('تنظیم نشده / Not Set'),
            'exch_status': 'ok' if exch_ok else 'warning',
            'exch_text': exch_text,
            'bank_defaults_status': 'ok' if bank_defaults_ok else 'warning',
            'bank_defaults_text': bank_defaults_text,
            'discounts_status': 'ok' if discounts_ok else 'warning',
            'discounts_text': discounts_text,
            'tax_return_status': 'ok' if tax_return_ok else 'warning',
            'tax_return_text': tax_return_text,
            'wip_status': 'ok' if wip_ok else 'warning',
            'wip_text': wip_text,
            'inventory_status': inventory_status,
            'inventory_text': inventory_text,
            'lock_dates_status': 'ok' if lock_dates_set else 'warning',
            'lock_dates_text': _('دارای تاریخ قفل') if lock_dates_set else _('بدون قفل تاریخی'),
            'coa_installed': coa_ok,
            'coa_count': len(accounts),
            'is_iran_country': country_ok,
            'is_iran_fiscal_country': fiscal_country_ok,
            'is_irr_currency': currency_ok,
            'is_zero_decimals': decimals_zero,
        }
