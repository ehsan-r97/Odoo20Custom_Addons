# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    signature = fields.Binary(string='مهر و امضای شرکت', help='تصویر مهر و امضای مجاز جهت درج در فوتر گزارش‌های رسمی')
    national_code = fields.Char(
        string='شناسه ملی / کد ملی',
        help='شناسه ملی ۱۱ رقمی شرکت (شخص حقوقی) یا کد ملی ۱۰ رقمی (شخص حقیقی) جهت درج در فاکتور',
    )
    economic_code = fields.Char(
        string='کد اقتصادی',
        help='شماره اقتصادی پرونده مالیاتی شرکت',
    )
    registration_no = fields.Char(
        string='شماره ثبت شرکت',
        help='شماره ثبت شرکت جهت درج در سربرگ فاکتور و پیش‌فاکتور رسمی',
    )
    sale_discount_product_id = fields.Many2one(
        'product.product',
        string='کالای تخفیف فاکتور',
        help='کالایی که به عنوان ردیف تخفیف کلی فاکتور یا پیش‌فاکتور استفاده می‌شود.',
    )
    quotation_default_note = fields.Html(
        string='متن و شرایط پیش‌فرض پیش‌فاکتور',
        translate=True,
        help='این متن به عنوان شرایط و توضیحات پیش‌فرض در پایین پیش‌فاکتورهای فروش درج می‌شود.',
    )
    invoice_default_note = fields.Html(
        string='متن و شرایط پیش‌فرض فاکتور',
        translate=True,
        help='این متن به عنوان شرایط و توضیحات پیش‌فرض در پایین فاکتورهای فروش درج می‌شود.',
    )
    persian_default_profile_id = fields.Many2one(
        'persian.invoice.profile',
        string='پروفایل پیش‌فرض فاکتور فارسی',
        domain="[('company_id', 'in', (False, id))]",
    )
    persian_bank_name = fields.Char(string='نام بانک')
    persian_bank_iban = fields.Char(string='شماره شبا (IBAN)')
    persian_bank_account = fields.Char(string='شماره حساب')
    persian_bank_card = fields.Char(string='شماره کارت')
    persian_footer_text = fields.Char(string='متن تکمیلی فوتر فاکتور')

    def get_quotation_default_note(self):
        self.ensure_one()
        return self.quotation_default_note or self.invoice_terms or False

    def get_invoice_default_note(self):
        self.ensure_one()
        return self.invoice_default_note or self.invoice_terms or False

    @api.model
    def action_open_default_terms(self):
        company = self.env.company
        view_id = self.env.ref('Persian_Invoice.view_persian_terms_company_form').id
        return {
            'name': 'تنظیم متن و شرایط پیش‌فرض پیش‌فاکتور و فاکتور',
            'type': 'ir.actions.act_window',
            'res_model': 'res.company',
            'res_id': company.id,
            'view_mode': 'form',
            'views': [(view_id, 'form')],
            'target': 'new',
        }

    def action_open_persian_settings(self):
        company = self[:1] or self.env.company
        settings = self.env['persian.invoice.settings'].create({'company_id': company.id})
        view_id = self.env.ref('Persian_Invoice.view_persian_invoice_central_settings').id
        return {
            'name': 'تنظیمات فاکتور و پیش‌فاکتور فارسی',
            'type': 'ir.actions.act_window',
            'res_model': 'persian.invoice.settings',
            'res_id': settings.id,
            'view_mode': 'form',
            'views': [(view_id, 'form')],
            'target': 'current',
        }

    def action_open_persian_setup_wizard(self):
        company = self[:1] or self.env.company
        wiz = self.env['persian.invoice.setup.wizard'].create({'company_id': company.id})
        return {
            'name': 'راه‌اندازی اولیه فاکتور و پیش‌فاکتور فارسی',
            'type': 'ir.actions.act_window',
            'res_model': 'persian.invoice.setup.wizard',
            'res_id': wiz.id,
            'view_mode': 'form',
            'target': 'new',
        }
