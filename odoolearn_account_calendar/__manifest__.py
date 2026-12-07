# -*- coding: utf-8 -*-
# @author: OdooLearn (https://odoolearn.ir)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl.html).
{
    "name": "انطباق تقویم شمسی در گزارشات مالی و حسابداری | OdooLearn",
    "summary": "گزارش‌گیری دقیق ترازنامه، صورت سود و زیان و اسناد مالی بر اساس سال و دوره‌های مالی خورشیدی",
    "description": """
ماژول انطباق تقویم شمسی در حسابداری اودولرن (OdooLearn Account Calendar)
========================================================================
این ماژول مکمل ماژول پایه تقویم شمسی بوده و فیلترهای زمانی، دوره‌های مالی ۴گانه (فصول شمسی) و گزارش‌های ترازنامه و سود و زیان را به صورت ۱۰۰٪ منطبق بر تاریخ‌های شمسی تنظیم می‌نماید.

ویژگی‌ها:
---------
* تطبیق خودکار بازه‌های زمانی گزارش‌های پویا (Dynamic Financial Reports) با ماه‌ها و فصول شمسی.
* پشتیبانی کامل از صورت‌حساب‌های بانکی، دفاتر کل و روزنامه، و تراز آزمایشی.
* محاسبه صحیح مرزهای ۲۹ و ۳۰ اسفند و سال‌های کبیسه در بستن دوره‌های مالی.

توسعه و پشتیبانی: OdooLearn (https://odoolearn.ir)
    """,
    "version": "20.0.1.0.0",
    "category": "Accounting/Accounting",
    "author": "OdooLearn | تیم توسعه و بومی‌سازی اودولرن",
    "website": "https://odoolearn.ir",
    "maintainer": "OdooLearn",
    "support": "info@odoolearn.ir",
    "license": "LGPL-3",

    "depends": [
        "account_reports",
        "odoolearn_general_calendar",
    ],
    "data": [
        "views/account_report_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
