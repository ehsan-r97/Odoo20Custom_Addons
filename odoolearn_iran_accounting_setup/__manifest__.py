# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

{
    'name': 'OdooLearn Iran Accounting Setup | پیکربندی و بومی‌سازی حسابداری ایران',
    'version': '20.0.1.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'Professional Iranian Accounting Configuration Wizard, Chart of Accounts, 8 Groups, Solar Fiscal Year, 0-Decimal Currency, System Defaults, Taxes, Journals, Health Dashboard & Visual Tutorial for Odoo 20',
    'description': """
OdooLearn Iran Accounting Setup for Odoo 20
============================================
بومی‌سازی تخصصی و استاندارد زیرساخت مالی و حسابداری ایران در Odoo 20 (Community & Enterprise)

این ماژول زیرساخت‌های استاندارد حسابداری، درخت و گروه‌های ۸ گانه حساب‌ها، سال مالی شمسی،
ارز ریال بدون اعشار، حساب‌ها و دفاتر پیش‌فرض سیستم، مالیات بر ارزش افزوده و معافیت‌ها،
دفاتر روزنامه تخصصی (چک‌ها، تسعیر، تعدیلات)، ارزش‌گذاری انبار، شروط پرداخت و بخش
آموزش تصویری حسابداری را متناسب با قوانین و استانداردهای مالی ایران آماده‌سازی می‌کند.

ویژگی‌های کلیدی و امکانات برجسته:
--------------------------------
* آموزش تصویری و راهنمای تعاملی حسابداری ایران در منوهای اختصاصی (Visual Tutorial)
* ویزارد ۱۰ مرحله‌ای هوشمند و تعاملی پیکربندی حسابداری ایران (10-Step Setup Wizard)
* ساختار استاندارد ۶ رقمی درخت حساب‌ها (Chart of Accounts) به همراه ۸ گروه حساب اصلی (کدهای ۱۱ تا ۶۱)
* تنظیم خودکار پایان سال مالی بر اساس سال شمسی (۲۹ اسفند / ۲۰ مارس)
* تنظیم ارز پایه ریال ایران (IRR) با حذف کامل ممیزهای اعشار و صفرهای اضافه
* پیکربندی هوشمند و ایمن خطوط مالیاتی ارزش افزوده (VAT ۱۰٪)، اقلام معاف ماده ۹ و صادرات نرخ صفر
* ایجاد نگاشت مالیاتی خودکار در موقعیت‌های مالیاتی (Fiscal Positions) برای اعمال معافیت و صادرات
* پیکربندی ژورنال‌های تخصصی ایران (چک‌های دریافتنی CHQR، چک‌های پرداختنی CHQP، تسعیر ارز EXCH، تعدیلات ارزش افزوده VATAD، بستن حساب‌ها CLOSE و اسناد انبار STJ)
* تنظیم حسابداری و ارزش‌گذاری موجودی انبار ادواری و دائمی (Periodic & Perpetual Inventory Valuation)
* تنظیم شروط پرداخت رایج بازرگانی ایران (نقدی، ۱۵، ۳۰، ۴۵، ۶۰، ۹۰ روزه و مرحله‌ای)
* داشبورد پایش سلامت و وضعیت حسابداری ایران با نشانگرهای بصری (🟢 سبز / 🟡 زرد / 🔴 قرمز)
* پنل تنظیمات سریع در منوی پیکربندی حسابداری (Res Config Settings)
* معماری کاملاً غیرتخریبی (Non-Destructive) و ایمن با قابلیت استفاده مجدد هوشمند از داده‌های موجود (Zero Data Loss)
* ثبت دقیق لاگ‌های اجرایی، تاریخچه تغییرات و مجری عملیات (Execution Audit Logs)
* سازگاری کامل با محیط‌های چندشرکتی (Multi-Company) و ایزولاسیون کامل داده‌ها با قوانین دسترسی ir.rule
* بهینه‌سازی اختصاصی برای ساختار داده‌ها و معماری Odoo 20

توسعه‌دهنده: سینا محمدی
وب‌سایت مرجع، آموزش و پشتیبانی: https://odoolearn.ir
نگهدارنده: OdooLearn
    """,
    'author': 'OdooLearn.ir | سینا محمدی',
    'website': 'https://odoolearn.ir',
    'maintainer': 'OdooLearn',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'account',
    ],
    'data': [
        'security/ir.access.csv',
        'data/odoolearn_res_currency_data.xml',
        'data/odoolearn_account_tax_groups_data.xml',
        'data/odoolearn_account_payment_terms_data.xml',
        'data/odoolearn_iran_accounting_coa_data.xml',
        'data/odoolearn_account_taxes_data.xml',
        'data/odoolearn_account_journals_data.xml',
        'data/odoolearn_account_fiscal_positions_data.xml',
        'views/odoolearn_iran_accounting_tutorial_views.xml',
        'views/odoolearn_iran_accounting_menus.xml',
        'views/odoolearn_iran_accounting_wizard_views.xml',
        'views/odoolearn_iran_accounting_dashboard_views.xml',
        'views/odoolearn_iran_accounting_log_views.xml',
        'views/odoolearn_res_company_views.xml',
        'views/odoolearn_res_config_settings_views.xml',
    ],
    'demo': [],
    'images': ['static/description/banner.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
}
