# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    moadian_sstid = fields.Char(
        string='شناسه کالا / خدمت (۱۳ رقمی)',
        size=13,
        help='شناسه عمومی یا اختصاصی ۱۳ رقمی دریافت‌شده از سامانه stuffid.tax.gov.ir',
    )
    moadian_sstt = fields.Char(
        string='شرح کالا/خدمت در سامانه مودیان',
        help='در صورت خالی بودن، نام محصول به عنوان شرح کالا به سامانه مودیان ارسال می‌شود.',
    )
    moadian_mu = fields.Selection([
        ('164', '164 - عدد / دستگاه / فقره'),
        ('1627', '1627 - کیلوگرم'),
        ('1629', '1629 - تن'),
        ('163', '163 - متر'),
        ('165', '165 - متر مربع'),
        ('166', '166 - متر مکعب'),
        ('1610', '1610 - لیتر'),
        ('168', '168 - ساعت'),
        ('169', '169 - روز / نفر-روز'),
        ('161', '161 - بسته / کارتن'),
        ('1611', '1611 - شاخه / اصله'),
        ('1612', '1612 - جلد'),
        ('1613', '1613 - جفت'),
    ], string='واحد اندازه‌گیری (سامانه مودیان)', default='164',
       help='کد استاندارد واحد اندازه‌گیری در سامانه مودیان مالیاتی')

    moadian_olt = fields.Char(
        string='موضوع سایر مالیات و عوارض (olt)',
        help='اختیاری - در صورت مشمول بودن کالا به عوارض خاص قانونی وارد شود.',
    )
    moadian_olr = fields.Float(
        string='نرخ سایر مالیات و عوارض (%)',
        digits=(5, 2),
        default=0.0,
    )
