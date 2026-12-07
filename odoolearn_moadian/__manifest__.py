# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

{
    'name': 'OdooLearn Iran Moadian | سامانه مودیان مالیاتی اودو ۲۰',
    'version': '20.0.1.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'ماژول جامع و عمومی اتصال به سامانه مودیان مالیاتی ایران (API v2, JWS/JWE) برای تمامی شرکت‌ها در اودو ۲۰',
    'description': """
ماژول جامع سامانه مودیان مالیاتی ایران برای Odoo 20 (OdooLearn Iran Moadian)
=============================================================================
توسعه داده شده توسط سینا محمدی (https://odoolearn.ir)

این ماژول به صورت عمومی و استاندارد برای تمامی کسب‌وکارها و شرکت‌های ایرانی (تک‌شرکتی و چندشرکتی) در Odoo 20 Community و Enterprise طراحی شده است.

ویژگی‌های کلیدی:
----------------
* پشتیبانی کامل از پروتکل جدید سامانه مودیان (API v2) با امضای دیجیتال JWS (RS256) و رمزنگاری JWE (RSA-OAEP-256 + A256GCM)
* تولید و اعتبارسنجی خودکار شماره منحصر به فرد مالیاتی ۲۲ کاراکتری با الگوریتم Verhoeff
* پشتیبانی از ۳ محیط: عملیاتی (Production)، آزمایشی (Sandbox) و شبیه‌ساز تست آفلاین (Mock Mode)
* پشتیبانی از انواع صورتحساب الکترونیکی (نوع اول، دوم و سوم) و الگوهای فروش، ارزی، پیمانکاری و صادرات
* پشتیبانی از موضوعات صورتحساب: اصلی، اصلاحی، ابطالی و برگشت از فروش با اتصال به صورتحساب مرجع
* روش‌های تسویه نقدی، نسیه و نقدی/نسیه
* ثبت کد ملی، شناسه ملی، کد اقتصادی ۱۴ رقمی، کد پستی و کد شعبه برای مودی و طرف‌حساب‌ها
* ثبت شناسه ۱۳ رقمی کالا و خدمات (SSTID) و واحد اندازه‌گیری استاندارد مودیان روی محصولات
* ارسال تکی و گروهی فاکتورها، استعلام وضعیت دستی و خودکار (Cron Job)، ابطال و پیش‌نمایش JSON
* ثبت کامل لاگ‌های ارتباطی و نمایش خطاهای خوانا به زبان فارسی
* درج شماره منحصر به فرد مالیاتی روی نسخه چاپی (PDF) فاکتور فروش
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
        'data/ir_cron_data.xml',
        'views/res_company_views.xml',
        'views/res_config_settings_views.xml',
        'views/res_partner_views.xml',
        'views/product_template_views.xml',
        'views/account_move_views.xml',
        'views/moadian_log_views.xml',
        'views/moadian_batch_wizard_views.xml',
        'views/moadian_menus.xml',
        'report/account_move_report.xml',
    ],
    'demo': [],
    'images': ['static/description/banner.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
}
