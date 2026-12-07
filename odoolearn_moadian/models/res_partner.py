# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    moadian_person_type = fields.Selection([
        ('1', '۱ - شخص حقیقی'),
        ('2', '۲ - شخص حقوقی'),
        ('3', '۳ - مشارکت مدنی'),
        ('4', '۴ - اتباع غیرایرانی'),
    ], string='نوع شخص (سامانه مودیان)', compute='_compute_moadian_person_type', store=True, readonly=False)

    moadian_national_id = fields.Char(
        string='کد ملی / شناسه ملی / فراگیر',
        size=12,
        help='کد ملی ۱۰ رقمی (حقیقی)، شناسه ملی ۱۱ رقمی (حقوقی) یا شناسه فراگیر ۱۲ رقمی (اتباع)',
    )
    moadian_economic_code = fields.Char(
        string='کد اقتصادی (سامانه مودیان)',
        size=14,
        help='کد اقتصادی ۱۴ رقمی (یا ۱۱ رقمی قدیم). در صورت خالی بودن از فیلد شناسه مالیاتی (VAT) استفاده می‌شود.',
    )
    moadian_branch_code = fields.Char(
        string='کد شعبه خریدار',
        size=4,
        default='0000',
    )
    moadian_postal_code = fields.Char(
        string='کد پستی خریدار (۱۰ رقمی)',
        size=10,
        help='در صورت خالی بودن از فیلد کد پستی (Zip) استفاده می‌شود.',
    )
    moadian_passport_no = fields.Char(
        string='شماره گذرنامه (صادرات / اتباع)',
        size=20,
    )

    def _compute_moadian_person_type(self):
        for partner in self:
            if not partner.moadian_person_type:
                partner.moadian_person_type = '2' if partner.is_company else '1'
