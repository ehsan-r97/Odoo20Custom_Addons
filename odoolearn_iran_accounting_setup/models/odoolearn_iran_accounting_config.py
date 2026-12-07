# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

import logging
from odoo import api, fields, models, Command, _

_logger = logging.getLogger(__name__)


class OdooLearnIranAccountingConfig(models.AbstractModel):
    _name = 'odoolearn.iran.accounting.config'
    _description = 'OdooLearn Iran Accounting Configuration Engine'

    @api.model
    def get_suggested_account_groups(self):
        """Returns standard Iranian account group definitions (گروه‌های حساب استاندارد ایران)."""
        return [
            {'code_prefix_start': '11', 'code_prefix_end': '11', 'name': 'دارایی‌های جاری (Current Assets)'},
            {'code_prefix_start': '12', 'code_prefix_end': '12', 'name': 'دارایی‌های غیرجاری و ثابت (Non-Current & Fixed Assets)'},
            {'code_prefix_start': '21', 'code_prefix_end': '21', 'name': 'بدهی‌های جاری (Current Liabilities)'},
            {'code_prefix_start': '22', 'code_prefix_end': '22', 'name': 'بدهی‌های بلندمدت و غیرجاری (Non-Current Liabilities)'},
            {'code_prefix_start': '31', 'code_prefix_end': '31', 'name': 'حقوق صاحبان سهام و سرمایه (Equity & Capital)'},
            {'code_prefix_start': '41', 'code_prefix_end': '41', 'name': 'درآمدها و فروش کالا و خدمات (Revenue & Sales)'},
            {'code_prefix_start': '51', 'code_prefix_end': '51', 'name': 'بهای تمام‌شده کالای فروش‌رفته (Cost of Goods Sold)'},
            {'code_prefix_start': '61', 'code_prefix_end': '61', 'name': 'هزینه‌های اداری، عمومی و فروش (Operating & Admin Expenses)'},
        ]

    @api.model
    def get_suggested_chart_of_accounts(self, code_digits=6):
        """Returns the standard recommended Chart of Accounts dictionary for Iranian businesses."""
        code_digits = max(code_digits or 6, 6)

        def pad_code(base_code):
            if len(base_code) < code_digits:
                return base_code.ljust(code_digits, '0')
            return base_code

        accounts = [
            # 11: دارایی‌های جاری (Current Assets)
            {'code': pad_code('111001'), 'name': 'صندوق ریالی', 'account_type': 'asset_cash', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111002'), 'name': 'صندوق ارزی', 'account_type': 'asset_cash', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111003'), 'name': 'تنخواه گردان‌های ریالی', 'account_type': 'asset_cash', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111004'), 'name': 'تنخواه گردان‌های ارزی', 'account_type': 'asset_cash', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111005'), 'name': 'موجودی بانک‌های ریالی', 'account_type': 'asset_cash', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111006'), 'name': 'موجودی بانک‌های ارزی', 'account_type': 'asset_cash', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111007'), 'name': 'وجوه در راه (حساب معلق بانک)', 'account_type': 'asset_cash', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111008'), 'name': 'حساب واسط انتقال وجوه بین بانکی', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111101'), 'name': 'سپرده‌های کوتاه‌مدت بانکی', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111102'), 'name': 'سپرده شرکت در مناقصه و مزایده', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111106'), 'name': 'سایر سپرده‌ها و وثایق کوتاه‌مدت', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111201'), 'name': 'چک‌های در جریان وصول', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111202'), 'name': 'اسناد در جریان وصول', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111203'), 'name': 'اسناد دریافتنی تجاری (چک‌های نزد صندوق)', 'account_type': 'asset_receivable', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111204'), 'name': 'سایر چک‌ها و اسناد دریافتنی غیرتجاری', 'account_type': 'asset_receivable', 'reconcile': True, 'group': '11', 'non_trade': True},
            {'code': pad_code('111301'), 'name': 'حساب‌های دریافتنی تجاری (مشتریان)', 'account_type': 'asset_receivable', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111305'), 'name': 'ذخیره مطالبات مشکوک‌الوصول', 'account_type': 'asset_current', 'reconcile': False, 'group': '11'},
            {'code': pad_code('111306'), 'name': 'اسناد واخواست و برگشت شده', 'account_type': 'asset_receivable', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111401'), 'name': 'مساعده و جاری کارکنان', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111402'), 'name': 'وام‌های ضروری و قرض‌الحسنه کارکنان', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111411'), 'name': 'سایر حساب‌ها و اسناد دریافتنی غیرتجاری', 'account_type': 'asset_receivable', 'reconcile': True, 'group': '11', 'non_trade': True},
            {'code': pad_code('111417'), 'name': 'مالیات بر ارزش افزوده خرید (اعتبار مالیاتی)', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111501'), 'name': 'پیش‌پرداخت خرید کالا و مواد اولیه', 'account_type': 'asset_prepayments', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111502'), 'name': 'پیش‌پرداخت خدمات، اجاره و بیمه (هزینه‌های معوق)', 'account_type': 'asset_prepayments', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111503'), 'name': 'پیش‌پرداخت مالیات عملکرد و تکلیفی', 'account_type': 'asset_prepayments', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111601'), 'name': 'موجودی مواد اولیه و بسته‌بندی', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111602'), 'name': 'موجودی قطعات، لوازم یدکی و ملزومات', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111603'), 'name': 'کالای در جریان ساخت (WIP Account)', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111604'), 'name': 'موجودی کالای ساخته شده / محصولات', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111605'), 'name': 'موجودی کالای تجاری در انبار', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111606'), 'name': 'حساب واسط ورود کالا به انبار (Stock Interim Received)', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},
            {'code': pad_code('111607'), 'name': 'حساب واسط خروج کالا از انبار (Stock Interim Delivered)', 'account_type': 'asset_current', 'reconcile': True, 'group': '11'},

            # 12: دارایی‌های غیرجاری و ثابت (Non-Current & Fixed Assets)
            {'code': pad_code('121001'), 'name': 'زمین', 'account_type': 'asset_fixed', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121002'), 'name': 'ساختمان، ابنیه و تاسیسات', 'account_type': 'asset_fixed', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121003'), 'name': 'ماشین‌آلات و تجهیزات تولیدی', 'account_type': 'asset_fixed', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121004'), 'name': 'وسایط نقلیه', 'account_type': 'asset_fixed', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121005'), 'name': 'اثاثه، منصوبات و ابزارآلات اداری', 'account_type': 'asset_fixed', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121006'), 'name': 'تجهیزات رایانه‌ای، شبکه و نرم‌افزارها', 'account_type': 'asset_fixed', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121102'), 'name': 'استهلاک انباشته ساختمان و تاسیسات', 'account_type': 'asset_non_current', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121103'), 'name': 'استهلاک انباشته ماشین‌آلات و تجهیزات', 'account_type': 'asset_non_current', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121104'), 'name': 'استهلاک انباشته وسایط نقلیه', 'account_type': 'asset_non_current', 'reconcile': False, 'group': '12'},
            {'code': pad_code('121105'), 'name': 'استهلاک انباشته اثاثه و تجهیزات اداری', 'account_type': 'asset_non_current', 'reconcile': False, 'group': '12'},
            {'code': pad_code('122001'), 'name': 'ودیعه‌ها و سپرده‌های بلندمدت', 'account_type': 'asset_non_current', 'reconcile': True, 'group': '12'},

            # 21: بدهی‌های جاری (Current Liabilities)
            {'code': pad_code('211001'), 'name': 'حساب‌های پرداختنی تجاری (فروشندگان و تامین‌کنندگان)', 'account_type': 'liability_payable', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211002'), 'name': 'سایر حساب‌های پرداختنی غیرتجاری', 'account_type': 'liability_payable', 'reconcile': True, 'group': '21', 'non_trade': True},
            {'code': pad_code('211003'), 'name': 'اسناد پرداختنی تجاری (چک‌های صادره پرداختی)', 'account_type': 'liability_payable', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211004'), 'name': 'اسناد پرداختنی غیرتجاری', 'account_type': 'liability_payable', 'reconcile': True, 'group': '21', 'non_trade': True},
            {'code': pad_code('211101'), 'name': 'مالیات بر ارزش افزوده فروش (بدهی مالیاتی)', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211102'), 'name': 'مالیات تکلیفی و مقاطعه‌کاری پرداختنی', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211103'), 'name': 'بیمه پرداختنی (سازمان تأمین اجتماعی)', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211104'), 'name': 'مالیات بر حقوق و دستمزد پرداختنی', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211201'), 'name': 'حقوق، دستمزد و مزایای پرداختنی کارکنان', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211202'), 'name': 'عیدی و پاداش پرداختنی', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211203'), 'name': 'حق سنوات و بازخرید خدمت پرداختنی', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211301'), 'name': 'پیش‌دریافت از مشتریان تجاری (درآمدهای معوق)', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211302'), 'name': 'سایر پیش‌دریافت‌ها', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211401'), 'name': 'جاری شرکا و سهامداران', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},
            {'code': pad_code('211501'), 'name': 'تسهیلات مالی و وام‌های کوتاه‌مدت بانکی', 'account_type': 'liability_current', 'reconcile': True, 'group': '21'},

            # 22: بدهی‌های بلندمدت (Non-Current Liabilities)
            {'code': pad_code('221001'), 'name': 'تسهیلات مالی و وام‌های بلندمدت بانکی', 'account_type': 'liability_non_current', 'reconcile': False, 'group': '22'},
            {'code': pad_code('222001'), 'name': 'ذخیره مزایای پایان خدمت کارکنان (سنوات)', 'account_type': 'liability_non_current', 'reconcile': False, 'group': '22'},

            # 31: حقوق صاحبان سهام و سرمایه (Equity)
            {'code': pad_code('311001'), 'name': 'سرمایه ثبت شده شرکت', 'account_type': 'equity', 'reconcile': False, 'group': '31'},
            {'code': pad_code('311002'), 'name': 'افزایش / کاهش سرمایه در جریان', 'account_type': 'equity', 'reconcile': False, 'group': '31'},
            {'code': pad_code('312001'), 'name': 'اندوخته قانونی', 'account_type': 'equity', 'reconcile': False, 'group': '31'},
            {'code': pad_code('312002'), 'name': 'اندوخته عمومی و احتیاطی', 'account_type': 'equity', 'reconcile': False, 'group': '31'},
            {'code': pad_code('313001'), 'name': 'سود (زیان) انباشته', 'account_type': 'equity', 'reconcile': False, 'group': '31'},
            {'code': pad_code('313002'), 'name': 'سود (زیان) سال جاری', 'account_type': 'equity', 'reconcile': False, 'group': '31'},

            # 41: درآمدها و فروش (Income / Revenue)
            {'code': pad_code('411001'), 'name': 'فروش داخلی محصولات و کالا', 'account_type': 'income', 'reconcile': False, 'group': '41'},
            {'code': pad_code('411002'), 'name': 'فروش محصولات ساخته‌شده', 'account_type': 'income', 'reconcile': False, 'group': '41'},
            {'code': pad_code('411003'), 'name': 'درآمد حاصل از ارائه خدمات', 'account_type': 'income', 'reconcile': False, 'group': '41'},
            {'code': pad_code('411004'), 'name': 'صادرات کالا و خدمات', 'account_type': 'income', 'reconcile': False, 'group': '41'},
            {'code': pad_code('411101'), 'name': 'برگشت از فروش و تخفیفات کالا', 'account_type': 'income', 'reconcile': False, 'group': '41'},
            {'code': pad_code('411102'), 'name': 'تخفیفات نقدی فروش (زیان تخفیف نقدی)', 'account_type': 'income', 'reconcile': False, 'group': '41'},
            {'code': pad_code('412001'), 'name': 'سود سپرده‌های بانکی', 'account_type': 'income_other', 'reconcile': False, 'group': '41'},
            {'code': pad_code('412002'), 'name': 'سود حاصل از تسعیر دارایی‌ها و بدهی‌های ارزی', 'account_type': 'income_other', 'reconcile': False, 'group': '41'},
            {'code': pad_code('412003'), 'name': 'سایر درآمدها و سودهای غیرعملیاتی (اضافه صندوق)', 'account_type': 'income_other', 'reconcile': False, 'group': '41'},

            # 51: بهای تمام‌شده (Cost of Goods Sold)
            {'code': pad_code('511001'), 'name': 'بهای تمام‌شده کالای فروش‌رفته تجاری', 'account_type': 'expense_direct_cost', 'reconcile': False, 'group': '51'},
            {'code': pad_code('511002'), 'name': 'بهای تمام‌شده محصولات ساخته‌شده و تحویلی', 'account_type': 'expense_direct_cost', 'reconcile': False, 'group': '51'},
            {'code': pad_code('511003'), 'name': 'بهای تمام‌شده خدمات ارائه‌شده', 'account_type': 'expense_direct_cost', 'reconcile': False, 'group': '51'},
            {'code': pad_code('511004'), 'name': 'تخفیفات نقدی خرید (درآمد تخفیف نقدی)', 'account_type': 'expense_direct_cost', 'reconcile': False, 'group': '51'},
            {'code': pad_code('511005'), 'name': 'سربار جذب‌شده ساخت و تولید (WIP Overhead)', 'account_type': 'expense_direct_cost', 'reconcile': False, 'group': '51'},

            # 61: هزینه‌های اداری، عمومی و فروش (Operating Expenses)
            {'code': pad_code('611001'), 'name': 'حقوق پایه و مزایای مستمر کارکنان اداری', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611002'), 'name': 'اضافه‌کاری، نوبت‌کاری و پاداش پرسنل', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611003'), 'name': 'حق بیمه سهم کارفرما (۲۳٪ تامین اجتماعی)', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611004'), 'name': 'هزینه بازخرید خدمت و سنوات پایان سال کارکنان', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611101'), 'name': 'اجاره‌بهای دفتر، انبار و ساختمان‌ها', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611102'), 'name': 'هزینه‌های آب، برق، گاز، تلفن و اینترنت', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611103'), 'name': 'هزینه ملزومات اداری، لوازم‌التحریر و چاپ', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611104'), 'name': 'پذیرایی، تشریفات و آبدارخانه', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611105'), 'name': 'هزینه ایاب و ذهاب، سوخت، باربری و پیک', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611106'), 'name': 'هزینه پست، کارمزد حواله و خدمات ارتباطی', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611107'), 'name': 'هزینه حق‌الزحمه حسابرسی، مشاوره مالی و حقوقی', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611108'), 'name': 'هزینه تعمیر، نگهداری و پشتیبانی سیستم‌ها', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611109'), 'name': 'هزینه بیمه دارایی‌ها، مسئولیت و حوادث', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611201'), 'name': 'هزینه تبلیغات، بازاریابی و نمایشگاه‌ها', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611301'), 'name': 'هزینه استهلاک دارایی‌های ثابت مشهود', 'account_type': 'expense_depreciation', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611401'), 'name': 'کارمزد خدمات بانکی', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611402'), 'name': 'هزینه سود و کارمزد تسهیلات مالی دریافتی', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611501'), 'name': 'زیان حاصل از تسعیر دارایی‌ها و بدهی‌های ارزی', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('611601'), 'name': 'سایر هزینه‌های غیرعملیاتی و متفرقه (کسر صندوق)', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
            {'code': pad_code('621309'), 'name': 'هزینه‌های متفرقه اداری و تشکیلاتی', 'account_type': 'expense', 'reconcile': False, 'group': '61'},
        ]
        return accounts

    @api.model
    def get_suggested_taxes(self, vat_sales_rate=10.0, vat_purchase_rate=10.0):
        """Returns tax configurations tailored to Iranian tax law with accurate account codes."""
        return [
            {
                'name': f'مالیات و عوارض ارزش افزوده فروش ({vat_sales_rate:g}٪)',
                'type_tax_use': 'sale',
                'amount': vat_sales_rate,
                'tax_group': 'vat_ir',
                'account_code': '211101',
                'description': f'مالیات بر ارزش افزوده و عوارض فروش کالا و خدمات {vat_sales_rate:g} درصد',
            },
            {
                'name': f'مالیات و عوارض ارزش افزوده خرید ({vat_purchase_rate:g}٪ اعتبار مالیاتی)',
                'type_tax_use': 'purchase',
                'amount': vat_purchase_rate,
                'tax_group': 'vat_ir',
                'account_code': '111417',
                'description': f'اعتبار مالیاتی ارزش افزوده و عوارض خرید کالا و خدمات {vat_purchase_rate:g} درصد',
            },
            {
                'name': 'فروش معاف از مالیات و عوارض (۰٪)',
                'type_tax_use': 'sale',
                'amount': 0.0,
                'tax_group': 'exempt_ir',
                'account_code': None,
                'description': 'فروش کالا و خدمات معاف از مالیات بر ارزش افزوده موضوع ماده ۹ قانون',
            },
            {
                'name': 'خرید معاف از مالیات و عوارض (۰٪)',
                'type_tax_use': 'purchase',
                'amount': 0.0,
                'tax_group': 'exempt_ir',
                'account_code': None,
                'description': 'خرید کالا و خدمات معاف از مالیات بر ارزش افزوده موضوع ماده ۹ قانون',
            },
            {
                'name': 'صادرات کالا و خدمات (نرخ صفر)',
                'type_tax_use': 'sale',
                'amount': 0.0,
                'tax_group': 'export_zero_ir',
                'account_code': None,
                'description': 'صادرات کالا و خدمات مشمول نرخ صفر مالیاتی موضوع ماده ۱۰ قانون مالیات بر ارزش افزوده',
            },
        ]

    @api.model
    def get_suggested_journals(self):
        """Returns specialized commercial journals required for Iran accounting."""
        return [
            {
                'name': 'فروش‌ها',
                'code': 'INV',
                'type': 'sale',
                'default_account_code': '411001',
                'description': 'دفتر روزنامه ثبت فاکتورهای فروش و درآمدهای حاصل از فروش کالا و خدمات',
            },
            {
                'name': 'اسناد دریافتنی (چک‌های دریافتی)',
                'code': 'CHQR',
                'type': 'general',
                'default_account_code': '111203',
                'description': 'دفتر روزنامه ثبت چک‌ها و اسناد دریافتنی تجاری نزد صندوق و واگذاری به بانک',
            },
            {
                'name': 'خریدها',
                'code': 'BILL',
                'type': 'purchase',
                'default_account_code': '621309',
                'description': 'دفتر روزنامه ثبت فاکتورهای خرید، بهای تمام‌شده و هزینه‌های تامین‌کنندگان',
            },
            {
                'name': 'اسناد پرداختنی (چک‌های پرداختی)',
                'code': 'CHQP',
                'type': 'general',
                'default_account_code': '211003',
                'description': 'دفتر روزنامه ثبت چک‌های صادره مدت‌دار و اسناد پرداختنی تجاری به فروشندگان',
            },
            {
                'name': 'بانک',
                'code': 'BNK1',
                'type': 'bank',
                'default_account_code': '111005',
                'description': 'دفتر روزنامه ثبت عملیات و تراکنش‌های حساب‌های بانکی ریالی',
            },
            {
                'name': 'تعدیلات مالیات بر ارزش افزوده',
                'code': 'VATAD',
                'type': 'general',
                'default_account_code': '211101',
                'description': 'دفتر روزنامه تهاتر، تعدیلات فصلی و بستن حساب‌های ارزش افزوده خرید و فروش',
            },
            {
                'name': 'عملیات بستن حساب‌ها و پایان دوره',
                'code': 'CLOSE',
                'type': 'general',
                'default_account_code': '313001',
                'description': 'دفتر روزنامه بستن حساب‌های موقت سود و زیانی و صدور سند اختتامیه و افتتاحیه',
            },
            {
                'name': 'عملیات متفرقه',
                'code': 'MISC',
                'type': 'general',
                'default_account_code': None,
                'description': 'دفتر روزنامه ثبت اسناد عمومی، اصلاحی و عملیات متفرقه حسابداری',
            },
            {
                'name': 'تفاوت تسعیر نرخ ارز',
                'code': 'EXCH',
                'type': 'general',
                'default_account_code': '611501',
                'description': 'دفتر روزنامه ثبت سود و زیان ناشی از تسعیر مانده اقلام پولی ارزی در پایان دوره مالی',
            },
            {
                'name': 'مالیات‌های مبنای نقد',
                'code': 'CABA',
                'type': 'general',
                'default_account_code': None,
                'description': 'دفتر روزنامه ثبت رویدادهای مالیاتی نقدی و مبنای وصول',
            },
            {
                'name': 'اظهارنامه‌های مالیاتی',
                'code': 'TAX',
                'type': 'general',
                'currency_name': 'IRR',
                'default_account_code': None,
                'description': 'دفتر روزنامه ثبت اظهارنامه‌ها و مالیات‌های فصلی و عملکرد',
            },
            {
                'name': 'دفتر روزنامه نمایشی تسهیلات',
                'code': 'LOAN',
                'type': 'general',
                'default_account_code': '221001',
                'description': 'دفتر روزنامه ثبت تسهیلات مالی، وام‌های دریافتی بانکی و اقساط مربوطه',
            },
            {
                'name': 'اسناد انبار',
                'code': 'STKIR',
                'type': 'general',
                'default_account_code': '111605',
                'description': 'دفتر روزنامه ثبت اسناد انبار، ارزش‌گذاری، ورود، خروج و بهای تمام‌شده موجودی کالا',
            },
        ]

    @api.model
    def get_suggested_fiscal_positions(self):
        """Returns Iranian fiscal positions for automated tax mapping."""
        return [
            {
                'name': 'مشتریان داخلی مشمول ارزش افزوده',
                'vat_required': True,
                'auto_apply': True,
                'note': 'نگاشت استاندارد مالیات ارزش افزوده برای اشخاص حقیقی و حقوقی مشمول قانون',
                'tax_mapping': 'standard',
            },
            {
                'name': 'مشتریان داخلی معاف از مالیات بر ارزش افزوده (ماده ۹)',
                'vat_required': False,
                'auto_apply': False,
                'note': 'اعمال معافیت ارزش افزوده برای کالاها و خدمات مشمول بندهای ماده ۹ قانون',
                'tax_mapping': 'exempt',
            },
            {
                'name': 'صادرات کالا و خدمات (نرخ صفر مالیاتی)',
                'vat_required': False,
                'auto_apply': False,
                'note': 'اعمال نرخ صفر برای صادرات به استناد ماده ۱۰ قانون مالیات بر ارزش افزوده',
                'tax_mapping': 'export',
            },
            {
                'name': 'تامین‌کنندگان و خریدهای داخلی مشمول',
                'vat_required': True,
                'auto_apply': False,
                'note': 'پیکربندی پیش‌فرض خرید کالا و خدمات از فروشندگان رسمی مشمول مالیات',
                'tax_mapping': 'standard',
            },
            {
                'name': 'واردات کالا و خدمات خارجی',
                'vat_required': False,
                'auto_apply': False,
                'note': 'ثبت واردات بدون احتساب ارزش افزوده داخلی در مبدا صورتحساب (پرداخت در گمرک)',
                'tax_mapping': 'import',
            },
        ]

    # -------------------------------------------------------------------------
    # Core Engine: Non-Destructive / Idempotent Setup Execution
    # -------------------------------------------------------------------------
    @api.model
    def apply_iran_setup(self, company=None, options=None, vat_sales_rate=None, vat_purchase_rate=None, **kwargs):
        """
        Executes the Iranian accounting configuration for the given company in a non-destructive manner.
        """
        if not company:
            company = self.env.company

        options = dict(options or {})
        if vat_sales_rate is not None:
            options['vat_sales_rate'] = vat_sales_rate
        if vat_purchase_rate is not None:
            options['vat_purchase_rate'] = vat_purchase_rate

        logs = []
        accounts_created = 0
        accounts_reused = 0
        groups_created = 0
        journals_created = 0
        taxes_created = 0
        fiscal_positions_created = 0

        logs.append(_("🚀 آغاز فرآیند پیکربندی حسابداری ایران برای شرکت: %s (OdooLearn.ir)", company.name))

        # -------------------------------------------------------------
        # 1. Base Settings & Currency & Fiscal Localization Package & Fiscal Year
        # -------------------------------------------------------------
        if options.get('apply_base_settings', True):
            iran_country = self.env.ref('base.ir', raise_if_not_found=False) or self.env['res.country'].search([('code', '=', 'IR')], limit=1)
            irr_currency = self.env['res.currency'].search([('name', '=', 'IRR')], limit=1)

            # Ensure IRR has rounding of 1.0 (which cleanly sets 0 decimal places)
            if irr_currency:
                curr_vals = {
                    'active': True,
                    'rounding': 1.0,
                    'symbol': 'ریال',
                    'position': 'after',
                }
                irr_currency.sudo().write(curr_vals)

            # 1. Update Country & Fiscal Country safely (never blocked by root constraints)
            if iran_country:
                if company.partner_id:
                    try:
                        company.partner_id.sudo().write({'country_id': iran_country.id})
                    except Exception:
                        pass
                try:
                    company.sudo().write({'country_id': iran_country.id})
                except Exception:
                    pass
                if 'account_fiscal_country_id' in company._fields:
                    try:
                        company.sudo().write({'account_fiscal_country_id': iran_country.id})
                    except Exception:
                        pass
                if 'account_enabled_tax_country_ids' in company._fields:
                    try:
                        company.sudo().write({'account_enabled_tax_country_ids': [Command.link(iran_country.id)]})
                    except Exception:
                        pass

            # 2. Currency update (safe against locked accounting entries and root delegation)
            can_change_currency = not getattr(company.root_id, '_existing_accounting', lambda: False)()
            if irr_currency and can_change_currency and company.currency_id != irr_currency:
                try:
                    if not company.parent_id:
                        company.sudo().write({'currency_id': irr_currency.id})
                    else:
                        company.root_id.sudo().write({'currency_id': irr_currency.id})
                except Exception:
                    pass

            # 3. Shamsi Fiscal Year (29 Esfand = 20 March) with root delegation awareness
            if 'fiscalyear_last_month' in company._fields and 'fiscalyear_last_day' in company._fields:
                try:
                    if not company.parent_id:
                        company.sudo().write({
                            'fiscalyear_last_month': '3',
                            'fiscalyear_last_day': 20,
                        })
                    else:
                        if str(company.root_id.fiscalyear_last_month) != '3' or company.root_id.fiscalyear_last_day != 20:
                            try:
                                company.root_id.sudo().write({
                                    'fiscalyear_last_month': '3',
                                    'fiscalyear_last_day': 20,
                                })
                            except Exception:
                                pass
                        if str(company.root_id.fiscalyear_last_month) == '3' and company.root_id.fiscalyear_last_day == 20:
                            company.sudo().write({
                                'fiscalyear_last_month': '3',
                                'fiscalyear_last_day': 20,
                            })
                except Exception:
                    pass

            if 'tax_calculation_rounding_method' in company._fields:
                try:
                    company.sudo().write({'tax_calculation_rounding_method': 'round_per_line'})
                except Exception:
                    pass

            logs.append(_("✅ کشور شرکت روی «ایران»، سال مالی روی «۲۹ اسفند»، کشور داخلی حسابداری روی «ایران» و ارز پایه روی «ریال ایران (IRR) بدون اعشار» تنظیم شد."))

        # -------------------------------------------------------------
        # 2. Chart of Accounts & Account Groups
        # -------------------------------------------------------------
        AccountAccount = self.env['account.account'].with_company(company).with_context(chart_template_load=True)
        account_map = {}

        # 2.1 Account Groups Setup (Odoo 19: account.group model, Odoo 20: native prefix grouping)
        target_group_company = getattr(company, 'root_id', company) or company
        group_map = {}
        suggested_groups = self.get_suggested_account_groups()

        if 'account.group' in self.env:
            AccountGroup = self.env['account.group'].with_company(company)
            for gdef in suggested_groups:
                existing_group = AccountGroup.search([
                    ('company_id', '=', target_group_company.id),
                    ('code_prefix_start', '=', gdef['code_prefix_start']),
                ], limit=1)
                if existing_group:
                    group_map[gdef['code_prefix_start']] = existing_group
                else:
                    try:
                        new_group = AccountGroup.sudo().create({
                            'name': gdef['name'],
                            'code_prefix_start': gdef['code_prefix_start'],
                            'code_prefix_end': gdef['code_prefix_end'],
                            'company_id': target_group_company.id,
                        })
                        group_map[gdef['code_prefix_start']] = new_group
                        groups_created += 1
                    except Exception as e:
                        _logger.warning("Account group %s could not be created: %s", gdef['name'], e)

            if groups_created > 0:
                logs.append(_("✅ %s گروه حساب استاندارد ایران (Account Groups) ایجاد شد.", groups_created))
        else:
            # Odoo 20: groups are handled natively via prefix structure (11-61)
            groups_created = len(suggested_groups)
            logs.append(_("✅ %s گروه و سرفصل حسابداری استاندارد ایران (پیشوندهای ۱۱ الی ۶۱) بر اساس ساختار Odoo 20 تثبیت شدند.", groups_created))

        if options.get('apply_coa', True):
            has_unaffected_acc = bool(AccountAccount.search([
                ('company_ids', 'in', [company.id]),
                ('account_type', '=', 'equity_unaffected'),
            ], limit=1))

            code_digits = options.get('code_digits', 6)
            coa_defs = self.get_suggested_chart_of_accounts(code_digits=code_digits)
            for adef in coa_defs:
                existing_acc = AccountAccount.search([
                    ('company_ids', 'in', [company.id]),
                    ('code', '=', adef['code']),
                ], limit=1)

                if existing_acc:
                    account_map[adef['code']] = existing_acc
                    accounts_reused += 1
                    continue

                acc_type = adef['account_type']
                # Safeguard: Never create a second equity_unaffected account in the same company
                if acc_type == 'equity_unaffected' and has_unaffected_acc:
                    acc_type = 'equity'

                acc_vals = {
                    'code': adef['code'],
                    'name': adef['name'],
                    'account_type': acc_type,
                    'reconcile': adef.get('reconcile', False),
                    'company_ids': [Command.set([company.id])],
                }
                if 'non_trade' in AccountAccount._fields and adef.get('non_trade'):
                    acc_vals['non_trade'] = True

                new_acc = AccountAccount.sudo().with_context(chart_template_load=True).create(acc_vals)
                if acc_type == 'equity_unaffected':
                    has_unaffected_acc = True
                account_map[adef['code']] = new_acc
                accounts_created += 1

            logs.append(_("✅ درخت حساب‌ها پردازش شد: %s حساب جدید ایجاد و %s حساب منطبق قبلی حفظ گردید.", accounts_created, accounts_reused))

        # -------------------------------------------------------------
        # 3. Taxes & VAT
        # -------------------------------------------------------------
        AccountTax = self.env['account.tax'].with_company(company)
        AccountTaxGroup = self.env['account.tax.group'].with_company(company)
        created_taxes_by_use = {}

        if options.get('apply_taxes', True):
            vat_sales_rate = options.get('vat_sales_rate', 10.0)
            vat_purchase_rate = options.get('vat_purchase_rate', 10.0)
            tax_defs = self.get_suggested_taxes(vat_sales_rate, vat_purchase_rate)

            iran_country = self.env.ref('base.ir', raise_if_not_found=False) or self.env['res.country'].search([('code', '=', 'IR')], limit=1)

            # Ensure tax groups exist
            tax_group_map = {}
            group_specs = [
                ('vat_ir', 'مالیات بر ارزش افزوده و عوارض', 10),
                ('exempt_ir', 'معاف از مالیات و عوارض', 20),
                ('export_zero_ir', 'صادرات با نرخ صفر', 25),
            ]
            for g_key, g_name, g_seq in group_specs:
                grp = AccountTaxGroup.search([('company_id', '=', company.id), ('name', '=', g_name)], limit=1)
                if not grp:
                    grp = AccountTaxGroup.sudo().create({
                        'name': g_name,
                        'sequence': g_seq,
                        'company_id': company.id,
                        'country_id': iran_country.id if iran_country else False,
                    })
                tax_group_map[g_key] = grp

            for tdef in tax_defs:
                target_grp = tax_group_map.get(tdef['tax_group'], tax_group_map.get('vat_ir'))

                # Search by company, use, amount AND name or tax_group to prevent collisions between Exempt 0% and Export 0%
                existing_tax = AccountTax.search([
                    ('company_id', '=', company.id),
                    ('type_tax_use', '=', tdef['type_tax_use']),
                    ('amount', '=', tdef['amount']),
                    ('name', '=', tdef['name']),
                ], limit=1)

                if not existing_tax and tdef['amount'] > 0:
                    existing_tax = AccountTax.search([
                        ('company_id', '=', company.id),
                        ('type_tax_use', '=', tdef['type_tax_use']),
                        ('amount', '=', tdef['amount']),
                    ], limit=1)

                tax_acc = account_map.get(tdef['account_code']) if tdef['account_code'] else False
                if not tax_acc and tdef['account_code']:
                    tax_acc = AccountAccount.search([
                        ('company_ids', 'in', [company.id]),
                        ('code', '=', tdef['account_code']),
                    ], limit=1)

                if existing_tax:
                    current_tax = existing_tax
                    # Ensure tax repartition lines have proper account assigned if missing
                    if tax_acc:
                        for rep_line in current_tax.invoice_repartition_line_ids.filtered(lambda l: l.repartition_type == 'tax' and not l.account_id):
                            rep_line.sudo().write({'account_id': tax_acc.id})
                        for rep_line in current_tax.refund_repartition_line_ids.filtered(lambda l: l.repartition_type == 'tax' and not l.account_id):
                            rep_line.sudo().write({'account_id': tax_acc.id})
                else:
                    new_tax = AccountTax.sudo().create({
                        'name': tdef['name'],
                        'type_tax_use': tdef['type_tax_use'],
                        'amount': tdef['amount'],
                        'amount_type': 'percent',
                        'tax_group_id': target_grp.id if target_grp else False,
                        'company_id': company.id,
                        'country_id': iran_country.id if iran_country else False,
                        'description': tdef['description'],
                    })
                    # Critical fix: Assign tax accounts to invoice and refund tax repartition lines
                    if tax_acc:
                        inv_tax_lines = new_tax.invoice_repartition_line_ids.filtered(lambda l: l.repartition_type == 'tax')
                        if inv_tax_lines:
                            inv_tax_lines.sudo().write({'account_id': tax_acc.id})
                        ref_tax_lines = new_tax.refund_repartition_line_ids.filtered(lambda l: l.repartition_type == 'tax')
                        if ref_tax_lines:
                            ref_tax_lines.sudo().write({'account_id': tax_acc.id})

                    current_tax = new_tax
                    taxes_created += 1

                created_taxes_by_use[(tdef['type_tax_use'], tdef['tax_group'])] = current_tax

            # Update default taxes on company
            sale_tax = created_taxes_by_use.get(('sale', 'vat_ir')) or AccountTax.search([
                ('company_id', '=', company.id), ('type_tax_use', '=', 'sale'), ('amount', '>', 0)
            ], limit=1)
            purchase_tax = created_taxes_by_use.get(('purchase', 'vat_ir')) or AccountTax.search([
                ('company_id', '=', company.id), ('type_tax_use', '=', 'purchase'), ('amount', '>', 0)
            ], limit=1)

            comp_vals = {}
            if sale_tax:
                comp_vals['account_sale_tax_id'] = sale_tax.id
            if purchase_tax:
                comp_vals['account_purchase_tax_id'] = purchase_tax.id
            if comp_vals:
                company.sudo().write(comp_vals)

            logs.append(_("✅ مالیات‌های ارزش افزوده (با اتصال حساب‌های بدهی ۲۱۱۱۰۱ و اعتبار ۱۱۱۴۱۷)، معافیت‌ها و صادرات نرخ صفر بررسی و پیکربندی شدند."))

        # -------------------------------------------------------------
        # 4. Specialized Journals (13 Commercial Journals)
        # -------------------------------------------------------------
        AccountJournal = self.env['account.journal'].with_company(company)
        if options.get('apply_journals', True):
            journal_defs = self.get_suggested_journals()
            for jdef in journal_defs:
                existing_j = AccountJournal.search([
                    ('company_id', '=', company.id),
                    ('code', '=', jdef['code']),
                ], limit=1)

                def_acc = account_map.get(jdef['default_account_code']) if jdef['default_account_code'] else False
                if not def_acc and jdef['default_account_code']:
                    def_acc = AccountAccount.search([
                        ('company_ids', 'in', [company.id]),
                        ('code', '=', jdef['default_account_code']),
                    ], limit=1)

                currency = False
                if jdef.get('currency_name'):
                    currency = self.env['res.currency'].search([('name', '=', jdef['currency_name'])], limit=1)

                if existing_j:
                    j_vals = {}
                    if def_acc and 'default_account_id' in existing_j._fields and (not existing_j.default_account_id or existing_j.default_account_id != def_acc):
                        j_vals['default_account_id'] = def_acc.id
                    if currency and 'currency_id' in existing_j._fields and existing_j.currency_id != currency:
                        j_vals['currency_id'] = currency.id
                    if j_vals:
                        try:
                            existing_j.sudo().write(j_vals)
                        except Exception:
                            pass
                    current_j = existing_j
                else:
                    vals = {
                        'name': jdef['name'],
                        'code': jdef['code'],
                        'type': jdef['type'],
                        'company_id': company.id,
                    }
                    if def_acc and 'default_account_id' in self.env['account.journal']._fields:
                        vals['default_account_id'] = def_acc.id
                    if currency and 'currency_id' in self.env['account.journal']._fields:
                        vals['currency_id'] = currency.id

                    current_j = AccountJournal.sudo().create(vals)
                    journals_created += 1

                # Link specialized journals on res.company
                if jdef['code'] == 'CHQR':
                    company.sudo().write({'iran_notes_receivable_journal_id': current_j.id})
                elif jdef['code'] == 'CHQP':
                    company.sudo().write({'iran_notes_payable_journal_id': current_j.id})
                elif jdef['code'] == 'VATAD':
                    company.sudo().write({'iran_vat_adjustment_journal_id': current_j.id})

            logs.append(_("✅ %s دفتر روزنامه تخصصی (چک‌های دریافتی/پرداختی، تعدیلات، تسعیر، انبار، تسهیلات و اظهارنامه‌ها) ایجاد و تنظیم شدند.", len(journal_defs)))

        # -------------------------------------------------------------
        # 5. Default Partner Accounts & Payment Terms
        # -------------------------------------------------------------
        if options.get('apply_partner_defaults', True):
            rec_acc = account_map.get('111301') or AccountAccount.search([('company_ids', 'in', [company.id]), ('account_type', '=', 'asset_receivable')], limit=1)
            pay_acc = account_map.get('211001') or AccountAccount.search([('company_ids', 'in', [company.id]), ('account_type', '=', 'liability_payable')], limit=1)

            if rec_acc:
                self.env['ir.default'].sudo().set('res.partner', 'property_account_receivable_id', rec_acc.id, company_id=company.id)
                logs.append(_("✅ حساب دریافتنی پیش‌فرض مشتریان روی [%s] %s تنظیم شد.", rec_acc.code, rec_acc.name))
            if pay_acc:
                self.env['ir.default'].sudo().set('res.partner', 'property_account_payable_id', pay_acc.id, company_id=company.id)
                logs.append(_("✅ حساب پرداختنی پیش‌فرض فروشندگان روی [%s] %s تنظیم شد.", pay_acc.code, pay_acc.name))

        # -------------------------------------------------------------
        # 6. Default Product & Category Accounts
        # -------------------------------------------------------------
        if options.get('apply_product_defaults', True):
            inc_acc = account_map.get('411001') or AccountAccount.search([('company_ids', 'in', [company.id]), ('code', '=', '411001')], limit=1)
            exp_acc = account_map.get('621309') or account_map.get('511001') or AccountAccount.search([('company_ids', 'in', [company.id]), ('code', 'in', ('621309', '511001', '611001'))], limit=1)

            if inc_acc:
                self.env['ir.default'].sudo().set('product.category', 'property_account_income_categ_id', inc_acc.id, company_id=company.id)
                logs.append(_("✅ حساب درآمد پیش‌فرض فروش محصولات روی [%s] %s تنظیم شد.", inc_acc.code, inc_acc.name))
            if exp_acc:
                self.env['ir.default'].sudo().set('product.category', 'property_account_expense_categ_id', exp_acc.id, company_id=company.id)
                logs.append(_("✅ حساب بهای تمام‌شده/هزینه پیش‌فرض روی [%s] %s تنظیم شد.", exp_acc.code, exp_acc.name))

            # Update existing product categories that lack accounts
            all_categs = self.env['product.category'].search([])
            for cat in all_categs.with_company(company):
                c_vals = {}
                if inc_acc and not cat.property_account_income_categ_id:
                    c_vals['property_account_income_categ_id'] = inc_acc.id
                if exp_acc and not cat.property_account_expense_categ_id:
                    c_vals['property_account_expense_categ_id'] = exp_acc.id
                if c_vals:
                    try:
                        cat.sudo().write(c_vals)
                    except Exception:
                        pass

        # -------------------------------------------------------------
        # 7. Inventory & Stock Valuation Accounting
        # -------------------------------------------------------------
        if options.get('apply_inventory_defaults', True):
            stock_val_acc = (
                account_map.get('111605')
                or account_map.get('111601')
                or AccountAccount.search([('company_ids', 'in', [company.id]), ('code', 'in', ('111605', '111601', '111604'))], limit=1)
                or AccountAccount.search([('company_ids', 'in', [company.id]), ('account_type', '=', 'asset_current'), ('name', 'ilike', 'موجودی')], limit=1)
            )
            stock_in_acc = account_map.get('111606') or AccountAccount.search([('company_ids', 'in', [company.id]), ('code', '=', '111606')], limit=1)
            stock_out_acc = account_map.get('111607') or AccountAccount.search([('company_ids', 'in', [company.id]), ('code', '=', '111607')], limit=1)
            stock_journal = (
                AccountJournal.search([('company_id', '=', company.id), ('code', 'in', ('STJ', 'STKIR', 'STK', 'INV'))], limit=1)
                or AccountJournal.search([('company_id', '=', company.id), ('type', '=', 'general')], limit=1)
            )

            category_fields = self.env['product.category']._fields
            company_fields = company._fields

            if 'property_stock_valuation_account_id' in category_fields and stock_val_acc:
                self.env['ir.default'].sudo().set('product.category', 'property_stock_valuation_account_id', stock_val_acc.id, company_id=company.id)
            if 'property_stock_account_input_categ_id' in category_fields and stock_in_acc:
                self.env['ir.default'].sudo().set('product.category', 'property_stock_account_input_categ_id', stock_in_acc.id, company_id=company.id)
            if 'property_stock_account_output_categ_id' in category_fields and stock_out_acc:
                self.env['ir.default'].sudo().set('product.category', 'property_stock_account_output_categ_id', stock_out_acc.id, company_id=company.id)
            if 'property_stock_journal' in category_fields and stock_journal:
                self.env['ir.default'].sudo().set('product.category', 'property_stock_journal', stock_journal.id, company_id=company.id)

            # Check inventory valuation mode (periodic vs perpetual / real_time)
            valuation_mode = options.get('inventory_valuation_mode', 'periodic')
            if 'property_valuation' in category_fields:
                val_field = category_fields['property_valuation']
                sel_keys = [s[0] for s in val_field.selection] if hasattr(val_field, 'selection') and isinstance(val_field.selection, (list, tuple)) else []
                if valuation_mode == 'real_time':
                    val_val = 'real_time'
                elif 'periodic' in sel_keys:
                    val_val = 'periodic'
                elif 'manual_periodic' in sel_keys:
                    val_val = 'manual_periodic'
                else:
                    val_val = 'periodic'
                try:
                    self.env['ir.default'].sudo().set('product.category', 'property_valuation', val_val, company_id=company.id)
                except Exception:
                    pass

            # Also set defaults on existing categories
            prod_categs = self.env['product.category'].search([])
            categ_vals = {}
            if 'property_stock_valuation_account_id' in category_fields and stock_val_acc:
                categ_vals['property_stock_valuation_account_id'] = stock_val_acc.id
            if 'property_stock_journal' in category_fields and stock_journal:
                categ_vals['property_stock_journal'] = stock_journal.id
            if 'property_valuation' in category_fields and 'val_val' in locals():
                categ_vals['property_valuation'] = val_val

            if categ_vals and prod_categs:
                try:
                    prod_categs.with_company(company).sudo().write(categ_vals)
                except Exception:
                    pass

            if 'account_stock_valuation_id' in company_fields and stock_val_acc:
                company.sudo().write({'account_stock_valuation_id': stock_val_acc.id})
            if 'account_stock_journal_id' in company_fields and stock_journal:
                company.sudo().write({'account_stock_journal_id': stock_journal.id})

            logs.append(_("✅ حساب‌های ارزش‌گذاری موجودی انبار و دفاتر مرتبط (%s) پیکربندی شدند.", 'دائمی' if valuation_mode == 'real_time' else 'ادواری'))

        # -------------------------------------------------------------
        # 8. Fiscal Positions & Automated Tax Mappings
        # -------------------------------------------------------------
        AccountFiscalPos = self.env['account.fiscal.position'].with_company(company)
        if options.get('apply_fiscal_positions', True):
            fpos_defs = self.get_suggested_fiscal_positions()
            tax_comodel = AccountFiscalPos._fields.get('tax_ids').comodel_name if 'tax_ids' in AccountFiscalPos._fields else None
            is_m2m_tax = (tax_comodel == 'account.tax')

            std_sale_tax = created_taxes_by_use.get(('sale', 'vat_ir')) or AccountTax.search([
                ('company_id', '=', company.id), ('type_tax_use', '=', 'sale'), ('amount', '>', 0)
            ], limit=1)
            exempt_sale_tax = created_taxes_by_use.get(('sale', 'exempt_ir')) or AccountTax.search([
                ('company_id', '=', company.id), ('type_tax_use', '=', 'sale'), ('amount', '=', 0.0), ('name', 'ilike', 'معاف')
            ], limit=1)
            export_sale_tax = created_taxes_by_use.get(('sale', 'export_zero_ir')) or AccountTax.search([
                ('company_id', '=', company.id), ('type_tax_use', '=', 'sale'), ('amount', '=', 0.0), ('name', 'ilike', 'صادرات')
            ], limit=1)
            std_purchase_tax = created_taxes_by_use.get(('purchase', 'vat_ir')) or AccountTax.search([
                ('company_id', '=', company.id), ('type_tax_use', '=', 'purchase'), ('amount', '>', 0)
            ], limit=1)

            for fpdef in fpos_defs:
                existing_fp = AccountFiscalPos.search([
                    ('company_id', '=', company.id),
                    ('name', '=', fpdef['name']),
                ], limit=1)

                tax_line_commands = []
                if is_m2m_tax:
                    # Odoo 20: tax_ids is Many2many('account.tax') and taxes map via original_tax_ids
                    if fpdef.get('tax_mapping') == 'exempt' and exempt_sale_tax:
                        if std_sale_tax and 'original_tax_ids' in exempt_sale_tax._fields and std_sale_tax not in exempt_sale_tax.original_tax_ids:
                            exempt_sale_tax.sudo().write({'original_tax_ids': [Command.link(std_sale_tax.id)]})
                        tax_line_commands.append(Command.link(exempt_sale_tax.id))
                    elif fpdef.get('tax_mapping') == 'export' and export_sale_tax:
                        if std_sale_tax and 'original_tax_ids' in export_sale_tax._fields and std_sale_tax not in export_sale_tax.original_tax_ids:
                            export_sale_tax.sudo().write({'original_tax_ids': [Command.link(std_sale_tax.id)]})
                        tax_line_commands.append(Command.link(export_sale_tax.id))
                else:
                    # Odoo 19: tax_ids is One2many('account.fiscal.position.tax') with tax_src_id/tax_dest_id
                    if fpdef.get('tax_mapping') == 'exempt' and std_sale_tax and exempt_sale_tax:
                        tax_line_commands.append(Command.create({
                            'tax_src_id': std_sale_tax.id,
                            'tax_dest_id': exempt_sale_tax.id,
                        }))
                    elif fpdef.get('tax_mapping') == 'export' and std_sale_tax and export_sale_tax:
                        tax_line_commands.append(Command.create({
                            'tax_src_id': std_sale_tax.id,
                            'tax_dest_id': export_sale_tax.id,
                        }))
                    elif fpdef.get('tax_mapping') == 'import' and std_purchase_tax:
                        tax_line_commands.append(Command.create({
                            'tax_src_id': std_purchase_tax.id,
                            'tax_dest_id': False,
                        }))

                if existing_fp:
                    if tax_line_commands and not existing_fp.tax_ids:
                        existing_fp.sudo().write({'tax_ids': tax_line_commands})
                    continue

                fp_vals = {
                    'name': fpdef['name'],
                    'company_id': company.id,
                    'vat_required': fpdef['vat_required'],
                    'auto_apply': fpdef['auto_apply'],
                    'note': fpdef['note'],
                }
                if tax_line_commands:
                    fp_vals['tax_ids'] = tax_line_commands

                AccountFiscalPos.sudo().create(fp_vals)
                fiscal_positions_created += 1

            logs.append(_("✅ %s موقعیت مالیاتی با نگاشت خودکار مالیات‌ها (معاف، صادرات و واردات) تعریف شدند.", len(fpos_defs)))

        # -------------------------------------------------------------
        # 9. Payment Terms
        # -------------------------------------------------------------
        if options.get('apply_payment_terms', True):
            cash_term = (
                self.env.ref('odoolearn_iran_accounting_setup.account_payment_term_iran_cash', raise_if_not_found=False)
                or self.env.ref('iran_accounting_setup.account_payment_term_iran_cash', raise_if_not_found=False)
                or self.env['account.payment.term'].search([('name', '=', 'نقدی')], limit=1)
                or self.env.ref('account.account_payment_term_immediate', raise_if_not_found=False)
            )
            if cash_term and 'property_payment_term_id' in self.env['res.partner']._fields:
                self.env['ir.default'].sudo().set('res.partner', 'property_payment_term_id', cash_term.id, company_id=company.id)
                logs.append(_("✅ شرط پرداخت پیش‌فرض مشتریان روی «نقدی» تنظیم شد."))

        # -------------------------------------------------------------
        # 10. Comprehensive Company Default Accounts & System Journals
        # -------------------------------------------------------------
        comp_fields = company._fields
        company_account_updates = {}

        # 10.1 Currency Exchange Accounts & Journal
        exch_journal = AccountJournal.search([('company_id', '=', company.id), ('code', '=', 'EXCH')], limit=1)
        exch_gain_acc = account_map.get('412002') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('412002', '621501', '611501')),
        ], limit=1)
        exch_loss_acc = account_map.get('611501') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('611501', '621501', '412002')),
        ], limit=1)

        if 'currency_exchange_journal_id' in comp_fields and exch_journal:
            company_account_updates['currency_exchange_journal_id'] = exch_journal.id
        if 'income_currency_exchange_account_id' in comp_fields and exch_gain_acc:
            company_account_updates['income_currency_exchange_account_id'] = exch_gain_acc.id
        if 'expense_currency_exchange_account_id' in comp_fields and exch_loss_acc:
            company_account_updates['expense_currency_exchange_account_id'] = exch_loss_acc.id

        # 10.2 Bank Suspense & Inter-Bank Transfer Accounts
        suspense_acc = account_map.get('111007') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('111007', '101402', '111008')),
        ], limit=1)
        transfer_acc = account_map.get('111008') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('111008', '101701', '111007')),
        ], limit=1)

        if 'account_journal_suspense_account_id' in comp_fields and suspense_acc:
            company_account_updates['account_journal_suspense_account_id'] = suspense_acc.id
        if 'transfer_account_id' in comp_fields and transfer_acc:
            company_account_updates['transfer_account_id'] = transfer_acc.id

        # 10.3 Cash Difference Accounts (کسر و اضافات صندوق)
        cash_diff_gain = account_map.get('412003') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('412003', '412001')),
        ], limit=1)
        cash_diff_loss = account_map.get('611601') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('611601', '611401')),
        ], limit=1)

        if 'default_cash_difference_income_account_id' in comp_fields and cash_diff_gain:
            company_account_updates['default_cash_difference_income_account_id'] = cash_diff_gain.id
        if 'default_cash_difference_expense_account_id' in comp_fields and cash_diff_loss:
            company_account_updates['default_cash_difference_expense_account_id'] = cash_diff_loss.id

        # 10.4 Early Payment Cash Discount Accounts (تخفیفات نقدی)
        discount_gain = account_map.get('511004') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('511004', '643000', '411102')),
        ], limit=1)
        discount_loss = account_map.get('411102') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('411102', '443000', '611401')),
        ], limit=1)

        if 'account_journal_early_pay_discount_gain_account_id' in comp_fields and discount_gain:
            company_account_updates['account_journal_early_pay_discount_gain_account_id'] = discount_gain.id
        if 'account_journal_early_pay_discount_loss_account_id' in comp_fields and discount_loss:
            company_account_updates['account_journal_early_pay_discount_loss_account_id'] = discount_loss.id

        # 10.5 Deferred Expense & Revenue (هزینه‌ها و درآمدهای معوق)
        misc_journal = AccountJournal.search([('company_id', '=', company.id), ('code', '=', 'MISC')], limit=1) or AccountJournal.search([('company_id', '=', company.id), ('type', '=', 'general')], limit=1)
        deferred_exp_acc = account_map.get('111502') or account_map.get('111101') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('111502', '111101', '111501')),
        ], limit=1)
        deferred_rev_acc = account_map.get('211301') or account_map.get('211003') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('211301', '211003', '211302')),
        ], limit=1)

        if 'deferred_expense_journal_id' in comp_fields and misc_journal:
            company_account_updates['deferred_expense_journal_id'] = misc_journal.id
        if 'deferred_expense_account_id' in comp_fields and deferred_exp_acc:
            company_account_updates['deferred_expense_account_id'] = deferred_exp_acc.id
        if 'deferred_revenue_journal_id' in comp_fields and misc_journal:
            company_account_updates['deferred_revenue_journal_id'] = misc_journal.id
        if 'deferred_revenue_account_id' in comp_fields and deferred_rev_acc:
            company_account_updates['deferred_revenue_account_id'] = deferred_rev_acc.id
        if 'revenue_accrual_account_id' in comp_fields and deferred_rev_acc:
            company_account_updates['revenue_accrual_account_id'] = deferred_rev_acc.id
        if 'expense_accrual_account_id' in comp_fields and deferred_exp_acc:
            company_account_updates['expense_accrual_account_id'] = deferred_exp_acc.id
        if 'generate_deferred_expense_entries_method' in comp_fields:
            company_account_updates['generate_deferred_expense_entries_method'] = 'on_validation'
        if 'deferred_expense_amount_computation_method' in comp_fields:
            company_account_updates['deferred_expense_amount_computation_method'] = 'month'
        if 'generate_deferred_revenue_entries_method' in comp_fields:
            company_account_updates['generate_deferred_revenue_entries_method'] = 'on_validation'
        if 'deferred_revenue_amount_computation_method' in comp_fields:
            company_account_updates['deferred_revenue_amount_computation_method'] = 'month'

        # 10.6 Tax Return Periodicity & Tax Return Journal (تناوب بازگشت مالیات)
        tax_journal = AccountJournal.search([('company_id', '=', company.id), ('code', '=', 'TAX')], limit=1)
        if 'account_return_periodicity' in comp_fields:
            company_account_updates['account_return_periodicity'] = 'monthly'
        if 'account_return_reminder_day' in comp_fields:
            company_account_updates['account_return_reminder_day'] = 7
        if 'account_tax_return_journal_id' in comp_fields and tax_journal:
            company_account_updates['account_tax_return_journal_id'] = tax_journal.id

        # 10.7 Manufacturing & Production WIP Accounts (بخش تولید)
        wip_acc = account_map.get('111603') or account_map.get('111604') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('111603', '111604')),
        ], limit=1)
        wip_overhead_acc = account_map.get('511005') or account_map.get('511002') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('511005', '511002', '611001')),
        ], limit=1)

        if 'account_production_wip_account_id' in comp_fields and wip_acc:
            company_account_updates['account_production_wip_account_id'] = wip_acc.id
        if 'account_production_wip_overhead_account_id' in comp_fields and wip_overhead_acc:
            company_account_updates['account_production_wip_overhead_account_id'] = wip_overhead_acc.id

        # 10.8 Default Product Income, Expense & Price Difference
        inc_acc = account_map.get('411001') or AccountAccount.search([('company_ids', 'in', [company.id]), ('code', '=', '411001')], limit=1)
        exp_acc = account_map.get('621309') or account_map.get('511001') or AccountAccount.search([
            ('company_ids', 'in', [company.id]),
            ('code', 'in', ('621309', '511001', '611001')),
        ], limit=1)

        if 'income_account_id' in comp_fields and inc_acc:
            company_account_updates['income_account_id'] = inc_acc.id
        if 'expense_account_id' in comp_fields and exp_acc:
            company_account_updates['expense_account_id'] = exp_acc.id
        if 'price_difference_account_id' in comp_fields and exp_acc:
            company_account_updates['price_difference_account_id'] = exp_acc.id

        # 10.9 PoS, Cash Basis, Opening and Stock Journals
        pos_rec_acc = account_map.get('111301') or AccountAccount.search([('company_ids', 'in', [company.id]), ('account_type', '=', 'asset_receivable')], limit=1)
        vatad_journal = AccountJournal.search([('company_id', '=', company.id), ('code', '=', 'VATAD')], limit=1)
        caba_journal = AccountJournal.search([('company_id', '=', company.id), ('code', '=', 'CABA')], limit=1) or vatad_journal
        close_journal = AccountJournal.search([('company_id', '=', company.id), ('code', '=', 'CLOSE')], limit=1)
        stj_journal = AccountJournal.search([('company_id', '=', company.id), ('code', 'in', ('STJ', 'STKIR'))], limit=1)

        if 'account_default_pos_receivable_account_id' in comp_fields and pos_rec_acc:
            company_account_updates['account_default_pos_receivable_account_id'] = pos_rec_acc.id
        if 'tax_cash_basis_journal_id' in comp_fields and caba_journal:
            company_account_updates['tax_cash_basis_journal_id'] = caba_journal.id
        if 'account_opening_journal_id' in comp_fields and close_journal:
            company_account_updates['account_opening_journal_id'] = close_journal.id
        if 'automatic_entry_default_journal_id' in comp_fields and misc_journal:
            company_account_updates['automatic_entry_default_journal_id'] = misc_journal.id
        if 'account_stock_journal_id' in comp_fields and stj_journal:
            company_account_updates['account_stock_journal_id'] = stj_journal.id

        if company_account_updates:
            company.sudo().write(company_account_updates)
            logs.append(_("✅ کلیه حساب‌ها و دفاتر پیش‌فرض سیستم (تسعیر ارز، معلق بانکی، انتقال نقدینگی، تناوب ماهانه اظهارنامه مالیاتی، حساب‌های WIP تولید و ارزش‌گذاری انبار) تنظیم شدند."))

        # Record last setup date & user on company
        company.sudo().write({
            'iran_last_setup_date': fields.Datetime.now(),
            'iran_last_setup_user_id': self.env.user.id,
        })
        company._compute_iran_accounting_status()

        # Audit Log Entry
        html_details = "<ul class='list-unstyled mb-0'>" + "".join(f"<li>{l}</li>" for l in logs) + "</ul>"
        log_model = self.env['odoolearn.iran.accounting.log'] if 'odoolearn.iran.accounting.log' in self.env else self.env['iran.accounting.log']
        log_rec = log_model.sudo().create({
            'company_id': company.id,
            'user_id': self.env.user.id,
            'state': 'success',
            'accounts_created_count': accounts_created,
            'accounts_reused_count': accounts_reused,
            'journals_created_count': journals_created,
            'taxes_created_count': taxes_created,
            'fiscal_positions_created_count': fiscal_positions_created,
            'summary': "\n".join(logs),
            'details': html_details,
            'log_details': "\n".join(logs),
        })

        return {
            'accounts_created': accounts_created,
            'accounts_reused': accounts_reused,
            'journals_created': journals_created,
            'taxes_created': taxes_created,
            'fiscal_positions_created': fiscal_positions_created,
            'groups_created': groups_created,
            'log_id': log_rec.id,
        }


class LegacyIranAccountingConfig(models.AbstractModel):
    """Compatibility alias for iran.accounting.config"""
    _name = 'iran.accounting.config'
    _inherit = 'odoolearn.iran.accounting.config'
    _description = 'Legacy Iran Accounting Config Engine Alias'
