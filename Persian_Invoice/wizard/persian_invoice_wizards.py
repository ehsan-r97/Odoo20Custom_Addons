# -*- coding: utf-8 -*-
from odoo import api, fields, models
from ..models.persian_invoice_profile import (
    FONT_SELECTION,
    PROFILE_TYPE_SELECTION,
    TEMPLATE_SELECTION,
)


class PersianInvoiceSetupWizard(models.TransientModel):
    _name = 'persian.invoice.setup.wizard'
    _description = 'ویزارد راه‌اندازی اولیه فاکتور و پیش‌فاکتور فارسی'

    step = fields.Selection([
        ('1', '۱. نوع کسب‌وکار'),
        ('2', '۲. قالب چاپی'),
        ('3', '۳. پروفایل مشتریان'),
        ('4', '۴. سربرگ و هویت'),
        ('5', '۵. عناوین و ستون‌ها'),
        ('6', '۶. پیش‌نمایش و تأیید'),
    ], string='مرحله', default='1', required=True)

    company_id = fields.Many2one('res.company', string='شرکت', default=lambda self: self.env.company, required=True)

    # Step 1: Business type
    business_type = fields.Selection(PROFILE_TYPE_SELECTION, string='نوع کسب‌وکار', default='corporate', required=True)

    # Step 2: Templates & Appearance
    invoice_template = fields.Selection(TEMPLATE_SELECTION, string='قالب پیش‌فرض فاکتور', default='classic', required=True)
    quotation_template = fields.Selection(TEMPLATE_SELECTION, string='قالب پیش‌فرض پیش‌فاکتور', default='classic', required=True)
    font_family = fields.Selection(FONT_SELECTION, string='فونت گزارش', default='BYekan', required=True)
    primary_color = fields.Char(string='رنگ اصلی', default='#1a3a5c')
    secondary_color = fields.Char(string='رنگ فرعی', default='#2d4a3e')

    # Step 3: Default Profile
    profile_id = fields.Many2one('persian.invoice.profile', string='پروفایل پایه (اختیاری)')
    profile_name = fields.Char(string='نام پروفایل پیش‌فرض شرکت', default='پروفایل اختصاصی شرکت')

    # Step 4: Seller Header & Logo/Signature
    national_code = fields.Char(string='شناسه ملی / کد ملی', related='company_id.national_code', readonly=False)
    economic_code = fields.Char(string='کد اقتصادی', related='company_id.economic_code', readonly=False)
    registration_no = fields.Char(string='شماره ثبت شرکت', related='company_id.registration_no', readonly=False)
    signature = fields.Binary(string='مهر و امضای شرکت', related='company_id.signature', readonly=False)
    show_logo = fields.Boolean(string='نمایش لوگو', default=True)
    show_signature = fields.Boolean(string='نمایش مهر و امضا', default=True)
    show_bank_info = fields.Boolean(string='نمایش اطلاعات بانکی', default=False)
    bank_iban = fields.Char(string='شماره شبا (IBAN)', related='company_id.persian_bank_iban', readonly=False)

    # Step 5: Labels & Columns
    label_seller = fields.Char(string='عنوان فروشنده', default='مشخصات فروشنده')
    label_buyer = fields.Char(string='عنوان خریدار', default='مشخصات خریدار')
    label_item_desc = fields.Char(string='عنوان ستون کالا/خدمت', default='عنوان کالا/خدمت')
    col_code = fields.Boolean(string='ستون کد کالا', default=False)
    col_discount = fields.Boolean(string='ستون تخفیف', default=True)
    col_tax = fields.Boolean(string='ستون مالیات', default=True)
    show_qr_code = fields.Boolean(string='نمایش QR Code', default=False)

    def _reopen(self):
        return {
            'name': 'راه‌اندازی اولیه فاکتور و پیش‌فاکتور فارسی',
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_next(self):
        self.ensure_one()
        next_step = str(min(6, int(self.step) + 1))
        self.step = next_step
        return self._reopen()

    def action_prev(self):
        self.ensure_one()
        prev_step = str(max(1, int(self.step) - 1))
        self.step = prev_step
        return self._reopen()

    def action_apply(self):
        self.ensure_one()
        Profile = self.env['persian.invoice.profile']
        vals = {
            'name': self.profile_name or 'پروفایل اختصاصی شرکت',
            'company_id': self.company_id.id,
            'profile_type': self.business_type,
            'invoice_template': self.invoice_template,
            'quotation_template': self.quotation_template,
            'font_family': self.font_family,
            'primary_color': self.primary_color or '#1a3a5c',
            'secondary_color': self.secondary_color or '#2d4a3e',
            'show_logo': self.show_logo,
            'show_signature': self.show_signature,
            'show_bank_info': self.show_bank_info,
            'show_qr_code': self.show_qr_code,
            'label_seller': self.label_seller or 'مشخصات فروشنده',
            'label_buyer': self.label_buyer or 'مشخصات خریدار',
            'label_item_desc': self.label_item_desc or 'عنوان کالا/خدمت',
            'col_code': self.col_code,
            'col_discount': self.col_discount,
            'col_tax': self.col_tax,
        }
        if self.profile_id and self.profile_id.company_id == self.company_id:
            self.profile_id.write(vals)
            profile = self.profile_id
        else:
            profile = Profile.create(vals)
        profile.action_set_as_company_default()
        return {'type': 'ir.actions.act_window_close'}


class PersianInvoicePrintWizard(models.TransientModel):
    _name = 'persian.invoice.print.wizard'
    _description = 'چاپ با قالب جایگزین (بدون تغییر تنظیمات سند)'

    res_model = fields.Char(required=True)
    res_id = fields.Integer(required=True)
    template = fields.Selection(TEMPLATE_SELECTION, string='انتخاب قالب چاپی', default='classic', required=True)
    informal = fields.Boolean(string='چاپ در حالت غیررسمی', default=False)

    def action_print(self):
        self.ensure_one()
        record = self.env[self.res_model].browse(self.res_id)
        if self.res_model == 'sale.order':
            report = self.env.ref('Persian_Invoice.action_report_saleorder_formal')
        else:
            report = self.env.ref('Persian_Invoice.action_report_account_invoices')
        return report.with_context(
            persian_ignore_snapshot=True,
            persian_template_override=self.template,
            persian_informal_override=self.informal,
        ).report_action(record)


class PersianInvoiceSettings(models.TransientModel):
    _name = 'persian.invoice.settings'
    _description = 'تنظیمات جامع فاکتور و پیش‌فاکتور فارسی'

    company_id = fields.Many2one(
        'res.company',
        string='شرکت',
        default=lambda self: self.env.company,
        required=True,
        domain=lambda self: [('id', 'in', self.env.companies.ids)],
    )
    last_env_company_id = fields.Integer(
        default=lambda self: self.env.company.id,
    )
    persian_default_profile_id = fields.Many2one(related='company_id.persian_default_profile_id', readonly=False)
    sale_discount_product_id = fields.Many2one(related='company_id.sale_discount_product_id', readonly=False)
    national_code = fields.Char(related='company_id.national_code', readonly=False)
    economic_code = fields.Char(related='company_id.economic_code', readonly=False)
    registration_no = fields.Char(related='company_id.registration_no', readonly=False)
    signature = fields.Binary(related='company_id.signature', readonly=False)
    persian_bank_name = fields.Char(related='company_id.persian_bank_name', readonly=False)
    persian_bank_account = fields.Char(related='company_id.persian_bank_account', readonly=False)
    persian_bank_card = fields.Char(related='company_id.persian_bank_card', readonly=False)
    persian_bank_iban = fields.Char(related='company_id.persian_bank_iban', readonly=False)
    persian_footer_text = fields.Char(related='company_id.persian_footer_text', readonly=False)
    quotation_default_note = fields.Html(related='company_id.quotation_default_note', readonly=False)
    invoice_default_note = fields.Html(related='company_id.invoice_default_note', readonly=False)

    def web_read(self, specification):
        # Sync with Odoo's top-bar company switcher when the user changes active company
        current_company = self.env.company
        for rec in self:
            if rec.last_env_company_id != current_company.id:
                rec.write({
                    'company_id': current_company.id,
                    'last_env_company_id': current_company.id,
                })
        return super().web_read(specification)

    def action_open_persian_setup_wizard(self):
        self.ensure_one()
        return self.company_id.action_open_persian_setup_wizard()
