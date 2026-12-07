# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    national_code = fields.Char(
        string='شناسه ملی / کد ملی',
        help='شناسه ملی ۱۱ رقمی (اشخاص حقوقی) یا کد ملی ۱۰ رقمی (اشخاص حقیقی) جهت درج در فاکتور رسمی',
    )
    economic_code = fields.Char(
        string='کد اقتصادی',
        help='شماره اقتصادی پرونده مالیاتی مشتری یا طرف‌حساب جهت درج در فاکتور رسمی',
    )
    registration_no = fields.Char(
        string='شماره ثبت',
        help='شماره ثبت شرکت طرف‌حساب جهت درج در فاکتور رسمی',
    )
    persian_profile_id = fields.Many2one(
        'persian.invoice.profile',
        string='پروفایل چاپ فاکتور فارسی',
        help='در صورت انتخاب، تنظیمات چاپ این مشتری بر پروفایل پیش‌فرض شرکت اولویت دارد.',
    )

    @api.onchange('company_type', 'is_company')
    def _onchange_company_type_persian_profile(self):
        if self.persian_profile_id:
            return
        target_type = 'corporate' if (self.is_company or self.company_type == 'company') else 'individual'
        profile = self.env['persian.invoice.profile'].search([
            ('profile_type', '=', target_type),
            '|', ('company_id', '=', self.company_id.id or self.env.company.id), ('company_id', '=', False),
        ], limit=1)
        if profile:
            self.persian_profile_id = profile.id
