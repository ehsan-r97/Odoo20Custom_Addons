# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import api, fields, models, _, Command
from odoo.exceptions import UserError


class OdooLearnIranAccountingSetupWizard(models.TransientModel):
    _name = 'odoolearn.iran.accounting.setup.wizard'
    _description = 'OdooLearn Iran Accounting Configuration Wizard'

    company_id = fields.Many2one(
        'res.company',
        string='شرکت هدف (Target Company)',
        default=lambda self: self.env.company,
        required=True
    )

    state = fields.Selection([
        ('step_diagnosis', '۱. ارزیابی اولیه و گزارش وضعیت سیستم'),
        ('step_base_settings', '۲. تنظیمات پایه، کشور مالیاتی، سال مالی و ارز ریال'),
        ('step_chart_of_accounts', '۳. درخت حساب‌ها و گروه‌های حساب پیشنهادی'),
        ('step_taxes', '۴. مالیات‌ها و عوارض بر ارزش افزوده'),
        ('step_journals', '۵. دفاتر روزنامه تخصصی (چک‌ها، تسعیر، تعدیلات)'),
        ('step_partner_defaults', '۶. طرف‌حساب‌ها و شروط پرداخت ایران'),
        ('step_inventory_valuation', '۷. ارزش‌گذاری و حساب‌های انبار'),
        ('step_fiscal_positions', '۸. موقعیت‌های مالیاتی و معافیت‌ها'),
        ('step_preview', '۹. پیش‌نمایش تغییرات و تایید نهایی'),
        ('step_finished', '۱۰. پایان عملیات'),
    ], string='مرحله', default='step_diagnosis', required=True)

    # -------------------------------------------------------------------------
    # Selective Execution Options (Checkboxes)
    # -------------------------------------------------------------------------
    apply_base_settings = fields.Boolean(string='اعمال تنظیمات پایه، کشور مالی، سال مالی شمسی و ارز ریال بدون اعشار', default=True)
    apply_coa = fields.Boolean(string='ایجاد / تطبیق ساختار درخت حساب‌ها و گروه‌های حساب استاندارد ایران', default=True)
    apply_taxes = fields.Boolean(string='تعریف مالیات‌های بر ارزش افزوده، معافیت‌ها و صادرات', default=True)
    apply_journals = fields.Boolean(string='پیکربندی ژورنال‌های تخصصی (چک‌های دریافتی/پرداختی، تعدیلات، تسعیر، انبار)', default=True)
    apply_partner_defaults = fields.Boolean(string='تنظیم حساب‌های پیش‌فرض مشتریان و فروشندگان', default=True)
    apply_payment_terms = fields.Boolean(string='فعال‌سازی شروط پرداخت رایج در ایران (نقدی، ۱۵، ۳۰، ۴۵، ۶۰، ۹۰ روزه)', default=True)
    apply_product_defaults = fields.Boolean(string='تنظیم حساب‌های پیش‌فرض درآمد و هزینه کالاها', default=True)
    apply_inventory_defaults = fields.Boolean(string='پیکربندی حساب‌ها و دفاتر انبارداری و ارزش‌گذاری موجودی', default=True)
    apply_fiscal_positions = fields.Boolean(string='تعریف موقعیت‌های مالیاتی (مشمول، معاف ماده ۹، صادرات)', default=True)

    # -------------------------------------------------------------------------
    # Configuration Inputs
    # -------------------------------------------------------------------------
    set_iran_country = fields.Boolean(string='تنظیم کشور شرکت روی ایران (IR)', default=True)
    set_iran_fiscal_country = fields.Boolean(string='تنظیم کشور داخلی حسابداری (Domestic Fiscal Country) روی ایران (IR)', default=True)
    set_shamsi_fiscalyear = fields.Boolean(string='تنظیم پایان سال مالی بر اساس سال شمسی (۲۹/۳۰ اسفند - ۲۰ مارس)', default=True)
    set_irr_currency = fields.Boolean(string='تنظیم ارز پایه شرکت روی ریال ایران (IRR) بدون اعشار (ممیز صفر)', default=True)
    vat_sales_rate = fields.Float(
        string='نرخ مالیات و عوارض ارزش افزوده فروش (٪)',
        default=10.0,
        help="نرخ متداول ارزش افزوده فروش بر اساس آخرین قوانین جاری"
    )
    vat_purchase_rate = fields.Float(
        string='نرخ مالیات و عوارض ارزش افزوده خرید (٪)',
        default=10.0,
        help="نرخ متداول اعتبار ارزش افزوده خرید بر اساس آخرین قوانین جاری"
    )
    code_digits = fields.Integer(string='تعداد ارقام کدینگ حساب‌ها', default=6)
    inventory_valuation_mode = fields.Selection([
        ('periodic', 'ادواری (Periodic - دستی در پایان دوره)'),
        ('real_time', 'دائمی (Perpetual / Automated - خودکار هنگام صدور فاکتور/رسید)'),
    ], string='روش ارزش‌گذاری موجودی انبار', default='periodic')

    # -------------------------------------------------------------------------
    # Direct Country & Currency Configuration Fields (Instant / Interactive)
    # -------------------------------------------------------------------------
    company_country_id = fields.Many2one(
        'res.country',
        string='کشور شرکت (Company Country)',
        compute='_compute_company_country_fields',
        inverse='_inverse_company_country',
        store=False,
        readonly=False,
    )
    company_fiscal_country_id = fields.Many2one(
        'res.country',
        string='کشور داخلی مالیاتی (Domestic Fiscal Country)',
        compute='_compute_company_country_fields',
        inverse='_inverse_company_fiscal_country',
        store=False,
        readonly=False,
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='ارز پایه شرکت (Base Currency)',
        compute='_compute_company_country_fields',
        inverse='_inverse_currency',
        store=False,
        readonly=False,
    )
    is_iran_country = fields.Boolean(
        string='آیا کشور شرکت ایران است؟',
        compute='_compute_is_iran_country',
        store=False,
    )

    @api.depends('company_id')
    def _compute_company_country_fields(self):
        for wizard in self:
            comp = wizard.company_id or self.env.company
            wizard.company_country_id = comp.country_id
            wizard.company_fiscal_country_id = getattr(comp, 'account_fiscal_country_id', comp.country_id)
            wizard.currency_id = comp.currency_id

    def _inverse_company_country(self):
        for wizard in self:
            comp = wizard.company_id or self.env.company
            if comp and wizard.company_country_id:
                if comp.partner_id:
                    comp.partner_id.sudo().write({'country_id': wizard.company_country_id.id})
                comp.sudo().write({'country_id': wizard.company_country_id.id})
                if 'account_fiscal_country_id' in comp._fields and not comp.account_fiscal_country_id:
                    comp.sudo().write({'account_fiscal_country_id': wizard.company_country_id.id})

    def _inverse_company_fiscal_country(self):
        for wizard in self:
            comp = wizard.company_id or self.env.company
            if comp and wizard.company_fiscal_country_id and 'account_fiscal_country_id' in comp._fields:
                comp.sudo().write({'account_fiscal_country_id': wizard.company_fiscal_country_id.id})

    def _inverse_currency(self):
        for wizard in self:
            comp = wizard.company_id or self.env.company
            if comp and wizard.currency_id:
                comp.sudo().write({'currency_id': wizard.currency_id.id})

    @api.depends('company_id', 'company_country_id', 'company_fiscal_country_id')
    def _compute_is_iran_country(self):
        for wizard in self:
            comp = wizard.company_id or self.env.company
            country = comp.country_id
            wizard.is_iran_country = bool(country and country.code == 'IR')

    @api.onchange('company_id')
    def _onchange_company_id(self):
        if self.company_id:
            self._compute_company_country_fields()

    def action_quick_set_iran_country(self):
        """Immediately sets company country and fiscal country to Iran, and base currency to IRR."""
        self.ensure_one()
        comp = self.company_id or self.env.company
        comp.action_quick_set_iran_country_and_currency()
        self._compute_diagnosis_html()
        return self._reopen_wizard()

    # -------------------------------------------------------------------------
    # Previews & Computed Views
    # -------------------------------------------------------------------------
    diagnosis_summary_html = fields.Html(string='خلاصه وضعیت سیستم', compute='_compute_diagnosis_html')
    preview_summary_html = fields.Html(string='پیش‌نمایش تغییرات پیشنهادی', compute='_compute_preview_html')
    execution_result_html = fields.Html(string='نتیجه اجرای عملیات')

    @api.depends('company_id', 'state')
    def _compute_diagnosis_html(self):
        for wizard in self:
            company = wizard.company_id or self.env.company
            diag = company.get_iran_accounting_diagnostics()

            def badge(status, text):
                color = 'success' if status == 'ok' else ('warning' if status == 'warning' else 'danger')
                icon = '🟢' if status == 'ok' else ('🟡' if status == 'warning' else '🔴')
                return f'<span class="badge bg-{color} text-{"dark" if status == "warning" else "white"} px-2 py-1">{icon} {text}</span>'

            html = f"""
            <div class="p-2" dir="rtl" style="font-family: Tahoma, Segoe UI, sans-serif;">
                <div class="alert alert-info border-0 shadow-sm mb-3" role="alert">
                    <h6 class="fw-bold mb-1">📊 گزارش ارزیابی تشخیصی وضعیت حسابداری شرکت: <strong>{company.name}</strong></h6>
                    <p class="mb-0 text-muted small">ماژول OdooLearn وضعیت حسابداری فعلی سیستم را تحلیل نموده است:</p>
                </div>
                <table class="table table-hover table-bordered align-middle bg-white shadow-sm mb-0">
                    <thead class="table-light">
                        <tr class="small text-dark">
                            <th style="width: 35%;">بخش مورد ارزیابی</th>
                            <th style="width: 40%;">وضعیت فعلی در سیستم</th>
                            <th style="width: 25%;">نتیجه بررسی</th>
                        </tr>
                    </thead>
                    <tbody class="small">
                        <tr>
                            <td>کشور شرکت (Company Country)</td>
                            <td>{diag['country_text']}</td>
                            <td>{badge(diag['country_status'], 'منطبق' if diag['country_status'] == 'ok' else 'نیازمند تنظیم')}</td>
                        </tr>
                        <tr>
                            <td>کشور داخلی حسابداری (Domestic Fiscal Country)</td>
                            <td>{diag['fiscal_country_text']}</td>
                            <td>{badge(diag['fiscal_country_status'], 'منطبق' if diag['fiscal_country_status'] == 'ok' else 'نیازمند تنظیم')}</td>
                        </tr>
                        <tr>
                            <td>بسته محلی‌سازی سال مالی (Fiscal Localization)</td>
                            <td>{diag['package_text']}</td>
                            <td>{badge(diag['package_status'], 'فعال' if diag['package_status'] == 'ok' else 'نیازمند تنظیم')}</td>
                        </tr>
                        <tr>
                            <td>دوره پایان سال مالی (پایان اسفند شمسی)</td>
                            <td>{diag['fiscalyear_text']}</td>
                            <td>{badge(diag['fiscalyear_status'], 'منطبق بر سال شمسی' if diag['fiscalyear_status'] == 'ok' else 'نیازمند تنظیم')}</td>
                        </tr>
                        <tr>
                            <td>ارز پایه شرکت (Base Currency)</td>
                            <td>{diag['currency_text']}</td>
                            <td>{badge(diag['currency_status'], 'منطبق' if diag['currency_status'] == 'ok' else 'نیازمند تنظیم')}</td>
                        </tr>
                        <tr>
                            <td>ساختار درخت حساب‌ها (Chart of Accounts)</td>
                            <td>{diag['coa_text']}</td>
                            <td>{badge(diag['coa_status'], 'فعال' if diag['coa_status'] == 'ok' else 'تنظیم‌نشده')}</td>
                        </tr>
                        <tr>
                            <td>گروه‌های حساب استاندارد (Account Groups)</td>
                            <td>{diag['groups_text']}</td>
                            <td>{badge(diag['groups_status'], 'فعال' if diag['groups_status'] == 'ok' else 'تنظیم‌نشده')}</td>
                        </tr>
                        <tr>
                            <td>مالیات‌های بر ارزش افزوده و عوارض</td>
                            <td>{diag['taxes_text']}</td>
                            <td>{badge(diag['taxes_status'], 'فعال' if diag['taxes_status'] == 'ok' else 'تنظیم‌نشده')}</td>
                        </tr>
                        <tr>
                            <td>دفاتر روزنامه تخصصی (چک‌ها، تسعیر، تعدیلات)</td>
                            <td>{diag['journals_text']}</td>
                            <td>{badge(diag['journals_status'], 'فعال' if diag['journals_status'] == 'ok' else 'تنظیم‌نشده')}</td>
                        </tr>
                        <tr>
                            <td>حسابداری و ارزش‌گذاری موجودی انبار</td>
                            <td>{diag['inventory_text']}</td>
                            <td>{badge(diag['inventory_status'], 'پیکربندی شده' if diag['inventory_status'] == 'ok' else 'نیازمند تنظیم')}</td>
                        </tr>
                        <tr>
                            <td>حساب‌های پیش‌فرض مشتریان و فروشندگان</td>
                            <td>{diag['receivable_account_text']} / {diag['payable_account_text']}</td>
                            <td>{badge(diag['receivable_account_status'], 'منطبق' if diag['receivable_account_status'] == 'ok' else 'فاقد حساب')}</td>
                        </tr>
                    </tbody>
                </table>
            </div>
            """
            wizard.diagnosis_summary_html = html

    @api.depends('company_id', 'apply_base_settings', 'apply_coa', 'apply_taxes', 'apply_journals',
                 'apply_partner_defaults', 'apply_product_defaults', 'apply_inventory_defaults',
                 'apply_fiscal_positions', 'apply_payment_terms', 'vat_sales_rate', 'vat_purchase_rate',
                 'code_digits', 'inventory_valuation_mode')
    def _compute_preview_html(self):
        for wizard in self:
            company = wizard.company_id or self.env.company
            AccountAccount = self.env['account.account'].with_company(company)
            AccountJournal = self.env['account.journal'].with_company(company)
            AccountTax = self.env['account.tax'].with_company(company)

            existing_acc_codes = set(AccountAccount.search([('company_ids', 'in', [company.id])]).mapped('code'))
            config_model = self.env['odoolearn.iran.accounting.config'] if 'odoolearn.iran.accounting.config' in self.env else self.env['iran.accounting.config']
            suggested_accs = config_model.get_suggested_chart_of_accounts(code_digits=wizard.code_digits)
            new_acc_count = sum(1 for a in suggested_accs if a['code'] not in existing_acc_codes) if wizard.apply_coa else 0
            reused_acc_count = sum(1 for a in suggested_accs if a['code'] in existing_acc_codes) if wizard.apply_coa else 0

            existing_journal_codes = set(AccountJournal.search([('company_id', '=', company.id)]).mapped('code'))
            suggested_journals = config_model.get_suggested_journals()
            new_journal_count = sum(1 for j in suggested_journals if j['code'] not in existing_journal_codes) if wizard.apply_journals else 0

            existing_tax_count = len(AccountTax.search([('company_id', '=', company.id)]))
            new_tax_count = 5 if wizard.apply_taxes and existing_tax_count == 0 else (2 if wizard.apply_taxes else 0)

            fpos_count = 5 if wizard.apply_fiscal_positions else 0
            pterms_count = 7 if wizard.apply_payment_terms else 0

            html = f"""
            <div class="p-3" dir="rtl" style="font-family: Tahoma, Segoe UI, sans-serif;">
                <div class="alert alert-warning border-0 shadow-sm mb-3" role="alert">
                    <h5 class="fw-bold mb-1">🔍 خلاصه و پیش‌نمایش تغییرات آماده اعمال</h5>
                    <p class="mb-0 small">کلیه عملیات با خط‌مشی حفظ ۱۰۰٪ اطلاعات قبلی (عدم تخریب و استفاده مجدد هوشمند از داده‌های موجود) انجام خواهد شد:</p>
                </div>
                <div class="row g-3">
                    <div class="col-md-6">
                        <ul class="list-group shadow-sm">
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                🌍 کشور و کشور مالیاتی داخلی:
                                <span class="badge bg-success rounded-pill" style="font-size: 13px;">ایران (IR)</span>
                            </li>
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                📅 دوره سال مالی:
                                <span class="badge bg-success rounded-pill" style="font-size: 13px;">۲۹ اسفند (پایان سال شمسی)</span>
                            </li>
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                💰 ارز پایه و حذف اعشار:
                                <span class="badge bg-success rounded-pill" style="font-size: 13px;">ریال ایران (IRR) - بدون ممیز</span>
                            </li>
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                📑 حساب‌های جدید در شرف ایجاد:
                                <span class="badge bg-primary rounded-pill" style="font-size: 13px;">{new_acc_count} حساب جدید ({wizard.code_digits} رقمی)</span>
                            </li>
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                🔄 حساب‌های موجود شناسایی‌شده و حفظ‌شده:
                                <span class="badge bg-secondary rounded-pill" style="font-size: 13px;">{reused_acc_count} حساب</span>
                            </li>
                        </ul>
                    </div>
                    <div class="col-md-6">
                        <ul class="list-group shadow-sm">
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                📂 گروه‌های حساب استاندارد ایران:
                                <span class="badge bg-primary rounded-pill" style="font-size: 13px;">۸ گروه حساب (۱۱ الی ۶۱)</span>
                            </li>
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                📖 ژورنال‌های تخصصی کاربردی:
                                <span class="badge bg-info text-dark rounded-pill" style="font-size: 13px;">{new_journal_count} ژورنال تخصصی</span>
                            </li>
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                ⚖️ مالیات‌ها و عوارض ارزش افزوده:
                                <span class="badge bg-success rounded-pill" style="font-size: 13px;">فروش {wizard.vat_sales_rate:g}٪ / خرید {wizard.vat_purchase_rate:g}٪</span>
                            </li>
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                🏢 موقعیت‌های مالیاتی و شروط پرداخت:
                                <span class="badge bg-primary rounded-pill" style="font-size: 13px;">{fpos_count} موقعیت / {pterms_count} شرط پرداخت</span>
                            </li>
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                🔒 خط‌مشی حفظ و ایمنی داده‌ها:
                                <span class="badge bg-success rounded-pill" style="font-size: 13px;">ایمن و بدون تخریب</span>
                            </li>
                        </ul>
                    </div>
                </div>
            </div>
            """
            wizard.preview_summary_html = html

    # -------------------------------------------------------------------------
    # Step Navigation Actions (10 Steps Flow)
    # -------------------------------------------------------------------------
    def action_next_step(self):
        self.ensure_one()
        states_order = [
            'step_diagnosis',
            'step_base_settings',
            'step_chart_of_accounts',
            'step_taxes',
            'step_journals',
            'step_partner_defaults',
            'step_inventory_valuation',
            'step_fiscal_positions',
            'step_preview',
            'step_finished',
        ]
        curr_idx = states_order.index(self.state)
        if curr_idx < len(states_order) - 1:
            self.state = states_order[curr_idx + 1]
        return self._reopen_wizard()

    def action_prev_step(self):
        self.ensure_one()
        states_order = [
            'step_diagnosis',
            'step_base_settings',
            'step_chart_of_accounts',
            'step_taxes',
            'step_journals',
            'step_partner_defaults',
            'step_inventory_valuation',
            'step_fiscal_positions',
            'step_preview',
            'step_finished',
        ]
        curr_idx = states_order.index(self.state)
        if curr_idx > 0:
            self.state = states_order[curr_idx - 1]
        return self._reopen_wizard()

    def action_apply_setup(self):
        """Executes the setup and transitions to finished step."""
        self.ensure_one()
        options = {
            'apply_base_settings': self.apply_base_settings,
            'apply_coa': self.apply_coa,
            'apply_taxes': self.apply_taxes,
            'apply_journals': self.apply_journals,
            'apply_partner_defaults': self.apply_partner_defaults,
            'apply_product_defaults': self.apply_product_defaults,
            'apply_inventory_defaults': self.apply_inventory_defaults,
            'apply_fiscal_positions': self.apply_fiscal_positions,
            'apply_payment_terms': self.apply_payment_terms,
            'code_digits': self.code_digits,
            'inventory_valuation_mode': self.inventory_valuation_mode,
        }

        config_model = self.env['odoolearn.iran.accounting.config'] if 'odoolearn.iran.accounting.config' in self.env else self.env['iran.accounting.config']
        result = config_model.sudo().apply_iran_setup(
            company=self.company_id,
            options=options,
            vat_sales_rate=self.vat_sales_rate,
            vat_purchase_rate=self.vat_purchase_rate,
        )

        res_html = f"""
        <div class="p-4 text-center" dir="rtl" style="font-family: Tahoma, Segoe UI, sans-serif;">
            <div class="mb-4">
                <span style="font-size: 55px;">🎉</span>
                <h3 class="fw-bold text-success mt-2">پیکربندی حسابداری ایران با موفقیت اعمال شد!</h3>
                <p class="text-muted">کلیه تنظیمات انتخابی برای شرکت <strong>{self.company_id.name}</strong> پیکربندی گردید.</p>
            </div>
            <div class="card shadow-sm border-0 bg-light p-3 text-end mx-auto" style="max-width: 600px;">
                <h6 class="fw-bold text-dark border-bottom pb-2">نتایج تجمیعی عملیات:</h6>
                <p class="mb-1">🌍 کشور شرکت و کشور مالیاتی داخلی: <strong>ایران (IR)</strong></p>
                <p class="mb-1">📅 دوره پایان سال مالی: <strong>۲۹ اسفند (۲۰ مارس - پایان سال شمسی)</strong></p>
                <p class="mb-1">💰 ارز پایه: <strong>ریال ایران (IRR) بدون اعشار و ممیز صفر</strong></p>
                <p class="mb-1">🇮🇷 بسته محلی‌سازی سال مالی: <strong>ایران (l10n_ir_account)</strong></p>
                <p class="mb-1">✅ تعداد گروه‌های حساب استاندارد: <strong>{result['groups_created']}</strong></p>
                <p class="mb-1">✅ تعداد حساب‌های ایجاد شده: <strong>{result['accounts_created']}</strong></p>
                <p class="mb-1">🔄 تعداد حساب‌های منطبق و حفظ شده: <strong>{result['accounts_reused']}</strong></p>
                <p class="mb-1">✅ تعداد ژورنال‌های تخصصی ایجاد شده: <strong>{result['journals_created']}</strong></p>
                <p class="mb-1">✅ تعداد مالیات‌های تعریف شده: <strong>{result['taxes_created']}</strong></p>
                <p class="mb-1">✅ موقعیت‌های مالیاتی: <strong>{result['fiscal_positions_created']}</strong></p>
                <p class="mb-0">📜 گزارش کامل در آرشیو لاگ‌ها (Log ID: #{result['log_id']}) ثبت گردید.</p>
            </div>
        </div>
        """
        self.execution_result_html = res_html
        self.state = 'step_finished'
        return self._reopen_wizard()

    def _reopen_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_view_dashboard(self):
        """Navigates to the Iran Accounting Dashboard."""
        dash_model = self.env['odoolearn.iran.accounting.dashboard'] if 'odoolearn.iran.accounting.dashboard' in self.env else self.env['iran.accounting.dashboard']
        return dash_model.action_open_company_dashboard()

    def action_view_logs(self):
        """Navigates to the audit logs."""
        log_model_name = 'odoolearn.iran.accounting.log' if 'odoolearn.iran.accounting.log' in self.env else 'iran.accounting.log'
        return {
            'type': 'ir.actions.act_window',
            'name': _('Iran Accounting Setup Logs'),
            'res_model': log_model_name,
            'view_mode': 'list,form',
            'domain': [('company_id', '=', self.company_id.id if self.company_id else self.env.company.id)],
            'target': 'current',
        }


class LegacyIranAccountingSetupWizard(models.TransientModel):
    """Compatibility alias for iran.accounting.setup.wizard"""
    _name = 'iran.accounting.setup.wizard'
    _inherit = 'odoolearn.iran.accounting.setup.wizard'
    _description = 'Legacy Iran Accounting Setup Wizard Alias'
