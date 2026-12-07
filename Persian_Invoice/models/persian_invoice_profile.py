# -*- coding: utf-8 -*-
import json
from odoo import api, fields, models, _

TEMPLATE_SELECTION = [
    ('classic', 'کلاسیک (رسمی و سازمانی)'),
    ('modern', 'مدرن (شرکتی و مینیمال‌رنگ)'),
    ('minimal', 'ساده و خلوت (Minimal)'),
    ('retail', 'فروشگاهی و خرده‌فروشی (Retail)'),
    ('service', 'خدماتی و پیمانکاری (Service)'),
]

PROFILE_TYPE_SELECTION = [
    ('corporate', 'شخص حقوقی و شرکتی'),
    ('individual', 'شخص حقیقی'),
    ('retail', 'فروشگاهی و خرده‌فروشی'),
    ('service', 'شرکت خدماتی'),
    ('manufacturing', 'تولیدی و صنعتی'),
    ('contracting', 'پیمانکاری'),
]

FONT_SELECTION = [
    ('BYekan', 'B Yekan (یکان)'),
    ('BNazanin', 'B Nazanin (نازنین)'),
    ('BTitr', 'B Titr (تیتر)'),
    ('vazirmatn-fd', 'Vazirmatn FD (وزیرمتن)'),
]


class PersianInvoiceProfile(models.Model):
    _name = 'persian.invoice.profile'
    _description = 'پروفایل قالب و تنظیمات فاکتور فارسی'
    _order = 'sequence, id'

    name = fields.Char(string='نام پروفایل', required=True, translate=True)
    active = fields.Boolean(string='فعال', default=True)
    sequence = fields.Integer(string='ترتیب', default=10)
    company_id = fields.Many2one(
        'res.company',
        string='شرکت',
        default=lambda self: self.env.company,
        index=True,
        help='در صورت خالی بودن، پروفایل برای تمام شرکت‌ها در دسترس است.',
    )
    profile_type = fields.Selection(
        PROFILE_TYPE_SELECTION,
        string='نوع پروفایل / مخاطب',
        default='corporate',
        required=True,
    )
    is_default = fields.Boolean(
        string='پروفایل پیش‌فرض شرکت',
        default=False,
    )

    # 1. General & Templates
    invoice_template = fields.Selection(
        TEMPLATE_SELECTION,
        string='قالب پیش‌فرض فاکتور',
        default='classic',
        required=True,
    )
    quotation_template = fields.Selection(
        TEMPLATE_SELECTION,
        string='قالب پیش‌فرض پیش‌فاکتور',
        default='classic',
        required=True,
    )
    is_informal = fields.Boolean(
        string='حالت غیررسمی (بدون سربرگ مالیاتی و امضا)',
        default=False,
    )
    paper_orientation = fields.Selection(
        [('Landscape', 'افقی (Landscape)'), ('Portrait', 'عمودی (Portrait)')],
        string='جهت کاغذ',
        default='Landscape',
        required=True,
    )
    use_jalali_date = fields.Boolean(string='استفاده از تاریخ شمسی', default=True)
    bilingual_mode = fields.Boolean(string='حالت دوزبانه (فارسی / انگلیسی)', default=False)

    # 2. Appearance
    primary_color = fields.Char(string='رنگ اصلی', default='#1a3a5c')
    secondary_color = fields.Char(string='رنگ فرعی', default='#2d4a3e')
    font_family = fields.Selection(
        FONT_SELECTION,
        string='فونت گزارش',
        default='BYekan',
        required=True,
    )
    font_size = fields.Selection(
        [('10', '۱۰ (کوچک)'), ('11', '۱۱ (استاندارد)'), ('12', '۱۲ (متوسط)'), ('13', '۱۳ (بزرگ)')],
        string='اندازه فونت',
        default='11',
        required=True,
    )

    # 3. Visibility Toggles
    show_logo = fields.Boolean(string='نمایش لوگو', default=True)
    show_header = fields.Boolean(string='نمایش سربرگ', default=True)
    show_footer = fields.Boolean(string='نمایش فوتر و جایگاه امضا', default=True)
    show_signature = fields.Boolean(string='نمایش مهر و امضای شرکت', default=True)
    show_seller_info = fields.Boolean(string='نمایش مشخصات فروشنده', default=True)
    show_buyer_info = fields.Boolean(string='نمایش مشخصات خریدار', default=True)
    show_seller_tax_info = fields.Boolean(string='نمایش اطلاعات مالیاتی فروشنده', default=True)
    show_buyer_tax_info = fields.Boolean(string='نمایش اطلاعات مالیاتی خریدار', default=True)
    show_notes = fields.Boolean(string='نمایش توضیحات و شرایط', default=True)
    show_payments = fields.Boolean(string='نمایش پرداخت‌ها در فاکتور', default=True)
    show_bank_info = fields.Boolean(string='نمایش اطلاعات بانکی', default=False)
    show_qr_code = fields.Boolean(string='نمایش QR Code سند', default=False)
    show_page_number = fields.Boolean(string='نمایش شماره صفحه', default=True)

    # 4. Custom Labels
    label_document_quotation = fields.Char(string='عنوان پیش‌فاکتور', default='پیش فاکتور فروش کالا و خدمات')
    label_document_order = fields.Char(string='عنوان سفارش فروش', default='سفارش فروش کالا و خدمات')
    label_document_invoice = fields.Char(string='عنوان فاکتور فروش', default='صورتحساب فروش کالا و خدمات')
    label_document_refund = fields.Char(string='عنوان برگشت از فروش', default='صورتحساب برگشت از فروش')
    label_seller = fields.Char(string='عنوان بخش فروشنده', default='مشخصات فروشنده')
    label_buyer = fields.Char(string='عنوان بخش خریدار', default='مشخصات خریدار')
    label_doc_number = fields.Char(string='عنوان شماره سند', default='شماره')
    label_doc_date = fields.Char(string='عنوان تاریخ سند', default='تاریخ')
    label_item_desc = fields.Char(string='عنوان ستون کالا/خدمات', default='عنوان کالا/خدمت')
    label_payable = fields.Char(string='عنوان مبلغ قابل پرداخت', default='مبلغ قابل پرداخت')

    # 5. Table Columns
    col_code = fields.Boolean(string='ستون کد کالا', default=False)
    col_unit = fields.Boolean(string='ستون واحد', default=True)
    col_qty = fields.Boolean(string='ستون مقدار', default=True)
    col_price_unit = fields.Boolean(string='ستون مبلغ واحد', default=True)
    col_gross = fields.Boolean(string='ستون مبلغ کل', default=True)
    col_discount = fields.Boolean(string='ستون تخفیف', default=True)
    col_after_discount = fields.Boolean(string='ستون مبلغ با تخفیف', default=True)
    col_tax = fields.Boolean(string='ستون مالیات', default=True)
    col_total = fields.Boolean(string='ستون مبلغ نهایی', default=True)
    col_description = fields.Boolean(string='نمایش توضیحات زیر عنوان کالا', default=True)

    # 6. Additional Info (Bank & Footer)
    bank_name = fields.Char(string='نام بانک')
    bank_iban = fields.Char(string='شماره شبا (IBAN)')
    bank_account = fields.Char(string='شماره حساب')
    bank_card = fields.Char(string='شماره کارت')
    footer_text = fields.Char(string='متن تکمیلی فوتر')

    def action_copy_profile(self):
        self.ensure_one()
        copy_rec = self.copy({'name': _('%s (کپی)', self.name), 'is_default': False})
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'persian.invoice.profile',
            'res_id': copy_rec.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_set_as_company_default(self):
        self.ensure_one()
        company = self.company_id or self.env.company
        other_defaults = self.search([('company_id', '=', company.id), ('is_default', '=', True), ('id', '!=', self.id)])
        if other_defaults:
            other_defaults.write({'is_default': False})
        self.is_default = True
        company.persian_default_profile_id = self.id
        return True

    def _to_config_dict(self, doc_kind='invoice'):
        self.ensure_one()
        tpl = self.invoice_template if doc_kind == 'invoice' else self.quotation_template
        return {
            'profile_id': self.id,
            'profile_name': self.name,
            'template': tpl or 'classic',
            'is_informal': self.is_informal,
            'paper_orientation': self.paper_orientation or 'Landscape',
            'use_jalali_date': self.use_jalali_date,
            'bilingual_mode': self.bilingual_mode,
            'primary_color': self.primary_color or '#1a3a5c',
            'secondary_color': self.secondary_color or '#2d4a3e',
            'font_family': self.font_family or 'BYekan',
            'font_size': int(self.font_size or 11),
            'show_logo': self.show_logo,
            'show_header': self.show_header,
            'show_footer': self.show_footer,
            'show_signature': self.show_signature,
            'show_seller_info': self.show_seller_info,
            'show_buyer_info': self.show_buyer_info,
            'show_seller_tax_info': self.show_seller_tax_info,
            'show_buyer_tax_info': self.show_buyer_tax_info,
            'show_notes': self.show_notes,
            'show_payments': self.show_payments,
            'show_bank_info': self.show_bank_info,
            'show_qr_code': self.show_qr_code,
            'show_page_number': self.show_page_number,
            'label_document_quotation': self.label_document_quotation or 'پیش فاکتور فروش کالا و خدمات',
            'label_document_order': self.label_document_order or 'سفارش فروش کالا و خدمات',
            'label_document_invoice': self.label_document_invoice or 'صورتحساب فروش کالا و خدمات',
            'label_document_refund': self.label_document_refund or 'صورتحساب برگشت از فروش',
            'label_seller': self.label_seller or 'مشخصات فروشنده',
            'label_buyer': self.label_buyer or 'مشخصات خریدار',
            'label_doc_number': self.label_doc_number or 'شماره',
            'label_doc_date': self.label_doc_date or 'تاریخ',
            'label_item_desc': self.label_item_desc or 'عنوان کالا/خدمت',
            'label_payable': self.label_payable or 'مبلغ قابل پرداخت',
            'col_code': self.col_code,
            'col_unit': self.col_unit,
            'col_qty': self.col_qty,
            'col_price_unit': self.col_price_unit,
            'col_gross': self.col_gross,
            'col_discount': self.col_discount,
            'col_after_discount': self.col_after_discount,
            'col_tax': self.col_tax,
            'col_total': self.col_total,
            'col_description': self.col_description,
            'bank_name': self.bank_name or '',
            'bank_iban': self.bank_iban or '',
            'bank_account': self.bank_account or '',
            'bank_card': self.bank_card or '',
            'footer_text': self.footer_text or '',
        }

    @api.model
    def _default_config_dict(self):
        return {
            'profile_id': False,
            'profile_name': 'پیش‌فرض کلاسیک',
            'template': 'classic',
            'is_informal': False,
            'paper_orientation': 'Landscape',
            'use_jalali_date': True,
            'bilingual_mode': False,
            'primary_color': '#1a3a5c',
            'secondary_color': '#2d4a3e',
            'font_family': 'BYekan',
            'font_size': 11,
            'show_logo': True,
            'show_header': True,
            'show_footer': True,
            'show_signature': True,
            'show_seller_info': True,
            'show_buyer_info': True,
            'show_seller_tax_info': True,
            'show_buyer_tax_info': True,
            'show_notes': True,
            'show_payments': True,
            'show_bank_info': False,
            'show_qr_code': False,
            'show_page_number': True,
            'label_document_quotation': 'پیش فاکتور فروش کالا و خدمات',
            'label_document_order': 'سفارش فروش کالا و خدمات',
            'label_document_invoice': 'صورتحساب فروش کالا و خدمات',
            'label_document_refund': 'صورتحساب برگشت از فروش',
            'label_seller': 'مشخصات فروشنده',
            'label_buyer': 'مشخصات خریدار',
            'label_doc_number': 'شماره',
            'label_doc_date': 'تاریخ',
            'label_item_desc': 'عنوان کالا/خدمت',
            'label_payable': 'مبلغ قابل پرداخت',
            'col_code': False,
            'col_unit': True,
            'col_qty': True,
            'col_price_unit': True,
            'col_gross': True,
            'col_discount': True,
            'col_after_discount': True,
            'col_tax': True,
            'col_total': True,
            'col_description': True,
            'bank_name': '',
            'bank_iban': '',
            'bank_account': '',
            'bank_card': '',
            'footer_text': '',
        }
