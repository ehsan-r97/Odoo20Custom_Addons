# -*- coding: utf-8 -*-
##############################################################################
#
#    Cheque Management Module (مدیریت چک‌های دریافتی و پرداختی)
#    Dedicated Release for Odoo 20 with Full Iranian Banking Standards
#
##############################################################################
{
    'name': 'مدیریت چک و اسناد تجاری در اودو ۲۰ (Cheque Management Suite Odoo 20)',
    'version': '20.0.1.0.0',
    'author': 'Globalteckz, Optimized for Odoo 20 by OdooLearn',
    'category': 'Accounting/Accounting',
    'summary': 'سامانه جامع و پیشرفته مدیریت چک‌های دریافتی و پرداختی صیادی با ثبت خودکار اسناد حسابداری دوبل در اودو ۲۰',
    'description': """
سامانه جامع مدیریت چک و اسناد تجاری در اودو ۲۰ (Cheque Management in Odoo 20)
================================================================================
امکانات کلیدی و بومی‌سازی شده ویژه اودو ۲۰:
- مدیریت کامل چک‌های دریافتی از مشتریان (اسناد دریافتنی تجاری)
- مدیریت کامل چک‌های پرداختی به تامین‌کنندگان (اسناد پرداختنی تجاری)
- پشتیبانی کامل از شناسه ۱۶ رقمی صیادی با پالایش خودکار اعداد فارسی، حذف خط تیره‌ها و فاصله‌ها
- ثبت خودکار اسناد دوبل حسابداری در تمامی مراحل:
  * ثبت اولیه و کسر بدهی/طلب طرف حساب
  * خواباندن به حساب (واگذاری به بانک جهت وصول در سررسید نزد اسناد در جریان وصول)
  * وصول و پاس شدن چک (شارژ قطعی حساب بانک در ۱ سطر بدون اقلام اضافی در معین)
  * واگذاری و خرج چک به شخص ثالث (ظهرنویسی) با سند حسابداری معتبر
  * برگشت چک (نکول و واخواست) با اصلاح خودکار حساب‌ها و بازگشت بدهی
  * استرداد لاشه چک و ابطال با لغو خودکار اسناد
- داشبورد تعاملی راهنمای گام‌به‌گام و ماتریس اسناد دوبل حسابداری (FAQ)
- سیستم هشدار خودکار چک‌های سررسید گذشته (معوق)
- پیوست تصاویر چک، اسناد و رهگیری کامل تغییرات (Chatter)
- گزارش‌های چاپی رسمی (PDF) با جمع مبالغ و محل امضا
    """,
    'website': 'https://odoolearn.ir',
    'depends': ['base', 'account', 'mail'],
    'license': 'LGPL-3',
    'images': ['static/description/banner.png'],
    'data': [
        'security/cheque_security.xml',
        'security/ir.access.csv',
        'data/ir_sequence_data.xml',
        'wizard/cheque_wizard.xml',
        'views/cheque_views.xml',
        'views/cheque_guide_view.xml',
        'views/res_config_settings_views.xml',
        'report/cheque_report.xml',
        'report/report_wizard_view.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'gt_cheque_management_odoo20/static/src/js/clipboard_patch.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
