# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import api, fields, models, _


class OdooLearnIranAccountingDashboard(models.Model):
    _name = 'odoolearn.iran.accounting.dashboard'
    _description = 'OdooLearn Iran Accounting Diagnostic Dashboard'
    _check_company_auto = True

    name = fields.Char(string='Dashboard Title', default=lambda self: _('Iran Accounting Health Dashboard'))
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, required=True)

    overall_status = fields.Selection([
        ('fully_configured', '🟢 سیستم کاملاً پیکربندی شده است (Fully Configured)'),
        ('partially_configured', '🟡 سیستم به صورت جزئی تنظیم شده و نیازمند بررسی است (Needs Review)'),
        ('not_configured', '🔴 سیستم برای حسابداری ایران تنظیم نشده است (Not Configured)'),
    ], string='وضعیت کلی سیستم', compute='_compute_dashboard_data')

    dashboard_html = fields.Html(string='نمای تشخیصی وضعیت سلامت حسابداری', compute='_compute_dashboard_data')

    @api.model
    def action_open_company_dashboard(self):
        """Finds or creates the dashboard record for current company and opens it cleanly in form view."""
        company = self.env.company
        dashboard = self.search([('company_id', '=', company.id)], limit=1)
        if not dashboard:
            dashboard = self.sudo().create({
                'company_id': company.id,
                'name': _('داشبورد وضعیت حسابداری ایران - %s', company.name),
            })
        return {
            'type': 'ir.actions.act_window',
            'name': _('داشبورد وضعیت حسابداری ایران'),
            'res_model': 'odoolearn.iran.accounting.dashboard',
            'res_id': dashboard.id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.depends('company_id')
    def _compute_dashboard_data(self):
        for rec in self:
            company = rec.company_id or self.env.company
            diag = company.get_iran_accounting_diagnostics()

            if (diag.get('coa_status') == 'ok' or diag.get('coa_installed')) and diag.get('fiscal_country_status') == 'ok' and diag.get('currency_status') == 'ok':
                rec.overall_status = 'fully_configured'
            elif diag.get('coa_status') in ('ok', 'warning') or diag.get('coa_count', 0) > 0 or diag.get('country_status') == 'ok':
                rec.overall_status = 'partially_configured'
            else:
                rec.overall_status = 'not_configured'

            def badge(status, text):
                if status == 'ok':
                    return f'<span class="badge rounded-pill bg-success text-white px-3 py-2" style="font-size: 13px;">🟢 {text}</span>'
                elif status == 'warning':
                    return f'<span class="badge rounded-pill bg-warning text-dark px-3 py-2" style="font-size: 13px;">🟡 {text}</span>'
                else:
                    return f'<span class="badge rounded-pill bg-danger text-white px-3 py-2" style="font-size: 13px;">🔴 {text}</span>'

            last_date_str = str(fields.Datetime.to_string(company.iran_last_setup_date)) if company.iran_last_setup_date else 'تاکنون اجرا نشده'

            html_content = f"""
            <div class="container-fluid p-2" dir="rtl" style="font-family: Tahoma, Segoe UI, sans-serif;">
                <div class="row g-3">
                    <!-- 1. Country & Currency & Localization & Fiscal Year -->
                    <div class="col-md-6">
                        <div class="card shadow-sm h-100 border-start border-4 border-primary">
                            <div class="card-body">
                                <h5 class="card-title fw-bold text-dark mb-3">🌍 کشور، محلی‌سازی، سال مالی و ارز پایه</h5>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>کشور شرکت (Company Country):</span>
                                    {badge(diag['country_status'], diag['country_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>کشور داخلی حسابداری (Domestic Fiscal Country):</span>
                                    {badge(diag['fiscal_country_status'], diag['fiscal_country_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>بسته محلی‌سازی سال مالی (Fiscal Localization):</span>
                                    {badge(diag['package_status'], diag['package_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>دوره پایان سال مالی (پایان اسفند شمسی):</span>
                                    {badge(diag['fiscalyear_status'], diag['fiscalyear_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span>ارز پایه شرکت (Currency - بدون اعشار):</span>
                                    {badge(diag['currency_status'], diag['currency_text'])}
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- 2. Chart of Accounts & Groups -->
                    <div class="col-md-6">
                        <div class="card shadow-sm h-100 border-start border-4 border-info">
                            <div class="card-body">
                                <h5 class="card-title fw-bold text-dark mb-3">📑 ساختار حساب‌ها و گروه‌های حساب</h5>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>وضعیت کدینگ حساب‌ها (Chart of Accounts):</span>
                                    {badge(diag['coa_status'], diag['coa_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>گروه‌های حساب استاندارد ایران (Account Groups):</span>
                                    {badge(diag['groups_status'], diag['groups_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span>ژورنال‌های تخصصی (چک/تسعیر/تعدیلات):</span>
                                    {badge(diag['journals_status'], diag['journals_text'])}
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- 3. Taxes & Fiscal Positions & Tax Returns -->
                    <div class="col-md-6">
                        <div class="card shadow-sm h-100 border-start border-4 border-success">
                            <div class="card-body">
                                <h5 class="card-title fw-bold text-dark mb-3">⚖️ مالیات‌ها، موقعیت‌ها و اظهارنامه مالیاتی</h5>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>مالیات بر ارزش افزوده و معافیت‌ها:</span>
                                    {badge(diag['taxes_status'], diag['taxes_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>موقعیت‌های مالیاتی (Fiscal Positions):</span>
                                    {badge(diag['fiscal_positions_status'], diag['fiscal_positions_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span>تناوب اظهارنامه و بازگشت مالیات (مهلت ۷ روز):</span>
                                    {badge(diag['tax_return_status'], diag['tax_return_text'])}
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- 4. Default Partner & Bank Accounts -->
                    <div class="col-md-6">
                        <div class="card shadow-sm h-100 border-start border-4 border-warning">
                            <div class="card-body">
                                <h5 class="card-title fw-bold text-dark mb-3">👥 حساب‌های پیش‌فرض طرف‌حساب‌ها و بانک</h5>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>حساب دریافتنی مشتریان:</span>
                                    {badge(diag['receivable_account_status'], diag['receivable_account_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>حساب پرداختنی فروشندگان:</span>
                                    {badge(diag['payable_account_status'], diag['payable_account_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span>تراکنش‌های بانکی (معلق و انتقال بین‌بانکی):</span>
                                    {badge(diag['bank_defaults_status'], diag['bank_defaults_text'])}
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- 5. Default Product, Exchange, WIP & Stock Accounts -->
                    <div class="col-md-6">
                        <div class="card shadow-sm h-100 border-start border-danger">
                            <div class="card-body">
                                <h5 class="card-title fw-bold text-dark mb-3">📦 حساب‌های کالا، انبار، تولید (WIP) و تسعیر</h5>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>حساب درآمد فروش محصولات:</span>
                                    {badge(diag['income_account_status'], diag['income_account_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>حساب هزینه / بهای تمام‌شده:</span>
                                    {badge(diag['expense_account_status'], diag['expense_account_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>حساب‌های کالای در جریان ساخت و سربار (WIP):</span>
                                    {badge(diag['wip_status'], diag['wip_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>ارزش‌گذاری حسابداری انبار:</span>
                                    {badge(diag['inventory_status'], diag['inventory_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span>تفاوت تسعیر ارز و تخفیفات نقدی:</span>
                                    {badge(diag['exch_status'], diag['exch_text'])}
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- 6. Safeguards & Lock Dates -->
                    <div class="col-md-6">
                        <div class="card shadow-sm h-100 border-start border-secondary">
                            <div class="card-body">
                                <h5 class="card-title fw-bold text-dark mb-3">🔒 قفل‌های زمانی و کنترل‌های امنیتی</h5>
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span>وضعیت Lock Dates حسابداری:</span>
                                    {badge(diag['lock_dates_status'], diag['lock_dates_text'])}
                                </div>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span>تاریخ آخرین پیکربندی ایران:</span>
                                    <span class="text-muted fw-bold">{last_date_str}</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            """
            rec.dashboard_html = html_content

    def action_open_wizard(self):
        """Opens the Iran Accounting Setup Wizard."""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Iran Accounting Configuration Wizard'),
            'res_model': 'odoolearn.iran.accounting.setup.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_company_id': self.company_id.id if self.company_id else self.env.company.id},
        }

    def action_open_logs(self):
        """Opens the execution audit logs."""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Iran Accounting Setup Logs'),
            'res_model': 'odoolearn.iran.accounting.log',
            'view_mode': 'list,form',
            'domain': [('company_id', '=', self.company_id.id if self.company_id else self.env.company.id)],
            'target': 'current',
        }


class LegacyIranAccountingDashboard(models.Model):
    """Compatibility alias for iran.accounting.dashboard"""
    _name = 'iran.accounting.dashboard'
    _inherit = 'odoolearn.iran.accounting.dashboard'
    _description = 'Legacy Iran Accounting Dashboard Alias'
