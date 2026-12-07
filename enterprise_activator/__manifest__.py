# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# Copyright (C) 2024-Today: Sina Mohammadi - OdooLearn (https://odoolearn.ir/)
# Author: Sina Mohammadi (سینا محمدی)
# License: LGPL-3 (http://www.gnu.org/licenses/lgpl-3.0.html)
{
    'name': "Odoo 20 Enterprise Activator | فعالساز دائمی انترپرایز اودو ۲۰",
    'summary': "فعالسازی مادام‌العمر و حذف کامل محدودیت‌های نسخه سازمانی اودو ۲۰ | Odoo 20 Enterprise Lifetime Activator",
    'description': """
ماژول فعال‌ساز دائمی نسخه سازمانی اودو ۲۰ (Odoo 20.0 Enterprise Activator)
==========================================================================
طراحی و توسعه یافته توسط: مهندس سینا محمدی (OdooLearn.ir)

ویژگی‌های برجسته:
----------------
* سازگاری ۱۰۰٪ با هسته جدید اودو ۲۰ و پایتون ۳.۱۳
* حذف کامل پیام‌ها، شمارنده‌ها و بنرهای هشدار انقضای لایسنس انترپرایز
* عدم برقراری ارتباط با سرور خارجی جهت ارتقای سرعت و عملکرد کاملاً آفلاین
* فعالسازی خودکار و دائمی بلافاصله پس از نصب ماژول
* نمایش وضعیت فعالسازی دائمی (Forever) در بخش تنظیمات عمومی
* پشتیبانی کامل از تمامی ماژول‌های سازمانی Odoo 20 Enterprise (استودیو، حسابداری پیشرفته، بارکد، اسناد، تولید و ...)

پشتیبانی و ارتباط با توسعه‌دهنده:
--------------------------------
* وب‌سایت رسمی: https://odoolearn.ir
* کانال رسمی تلگرام: https://t.me/odoolearnn
* شماره تماس و پشتیبانی: 09910108701
* ایمیل پشتیبانی: odoolearn.ir@gmail.com
    """,
    'author': "سینا محمدی (Sina Mohammadi) | OdooLearn",
    'website': "https://odoolearn.ir",
    'category': 'Technical',
    'version': '20.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'web_enterprise'],
    'data': [
        'data/update_notification.xml',
        'data/service_cron.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'enterprise_activator/static/src/webclient/**/*.xml',
        ],
    },
    'images': ['static/description/icon.png', 'static/description/theme_screenshot.png'],
    'installable': True,
    'application': False,
    'auto_install': False,
}
