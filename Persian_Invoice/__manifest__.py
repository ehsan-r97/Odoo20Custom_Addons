# -*- coding: utf-8 -*-
{
    'name': "فاکتور و پیش‌فاکتور رسمی فارسی (Persian Invoice)",
    'summary': "گزارش‌های رسمی و غیررسمی پیش‌فاکتور و فاکتور فروش فارسی به همراه تنظیم متن پیش‌فرض و امضا",
    'description': """
ماژول گزارش‌های رسمی فارسی (فاکتور و پیش‌فاکتور) | Odoo 20
===========================================================
طراحی و توسعه یافته توسط سینا محمدی — اودولرن (OdooLearn.ir)

ویژگی‌های کلیدی:
----------------
- طراحی اختصاصی و استاندارد گزارش‌های A4 افقی (Landscape) با قلم زیبا و خوانای وزیرمتن
- پشتیبانی کامل از هر دو قالب پیش‌فاکتور (sale.order) و صورتحساب نهایی (account.move)
- تفکیک حالت رسمی (با سربرگ و اطلاعات کامل خریدار و فروشنده) و غیررسمی
- فیلدهای هوشمند اطلاعات مالیاتی شرکت (شناسه ملی، شماره ثبت، کد اقتصادی و شماره شبا)
- امکان تعریف متن و شرایط پیش‌فرض پیش‌فاکتور و فاکتور در تنظیمات شرکت
- دکمه‌های کنترل سریع در هر سفارش/فاکتور جهت چاپ یا عدم چاپ یادداشت و بارگذاری متن پیش‌فرض
- درج خودکار تصویر مهر و امضای مجاز شرکت در خروجی چاپی
- تاریخ‌های دقیق جلالی (شمسی) با محاسبات خودکار تخفیف و مالیات
- مکانیسم هوشمند خودترمیمی دیتابیس جهت جلوگیری از بروز خطای ستون‌ها در ارتقای ماژول
    """,
    'author': "OdooLearn.ir | سینا محمدی",
    'maintainer': "OdooLearn",
    'website': "https://odoolearn.ir/",
    'category': 'Accounting/Localizations',
    'version': '20.0.3.0.0',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'sale',
        'account',
    ],

    'data': [
        'security/ir.access.csv',
        'data/persian_invoice_data.xml',

        'views/res_company_views.xml',
        'views/res_partner_views.xml',
        'views/persian_invoice_profile_views.xml',
        'views/persian_invoice_wizard_views.xml',
        'views/sale_order_views.xml',
        'views/account_move_views.xml',

        'report/report_paperformats.xml',
        'report/report_layout.xml',
        'report/report_actions.xml',
        'report/persian_templates.xml',
        'report/sale_order_templates.xml',
        'report/account_move_templates.xml',
    ],

    'assets': {
        'web.report_assets_common': [
            'Persian_Invoice/static/src/styles/*.scss',
        ],
    },
    'external_dependencies': {
        'python': ['jdatetime'],
    },
    'images': ['static/description/invoice_with_payment.jpg'],
    'installable': True,
    'application': True,
    'auto_install': False,
}
