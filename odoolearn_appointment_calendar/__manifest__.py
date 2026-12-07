# -*- coding: utf-8 -*-
# @author: OdooLearn (https://odoolearn.ir)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl.html).
{
    "name": "انطباق تقویم شمسی در رزرو و قرار ملاقات‌ها (Appointments) | OdooLearn",
    "summary": "نمایش صحیح تقویم و نوبت‌دهی آنلاین بر اساس ماه‌ها، هفته‌ها و روزهای شمسی",
    "description": """
ماژول انطباق تقویم شمسی در سیستم نوبت‌دهی اودولرن (OdooLearn Appointment Calendar)
========================================================================================
این ماژول مرزهای ماه‌ها و اسلات‌های زمانی سیستم رزرواسیون و قرارهای ملاقات آنلاین اودو را بر مبنای تقویم رسمی شمسی اصلاح می‌نماید.

ویژگی‌ها:
---------
* تنظیم تقویم وب‌سایت نوبت‌دهی از شنبه تا جمعه (جمعه به عنوان تعطیل رسمی).
* نام‌گذاری ماه‌های خورشیدی (فروردین تا اسفند) در انتخاب اسلات‌های رزرو.
* جلوگیری از ناهماهنگی زمانی در ثبت قرارهای ملاقات مشتریان.

توسعه و پشتیبانی: OdooLearn (https://odoolearn.ir)
    """,
    "version": "20.0.1.0.0",
    "category": "Services/Appointment",
    "author": "OdooLearn | تیم توسعه و بومی‌سازی اودولرن",
    "website": "https://odoolearn.ir",
    "maintainer": "OdooLearn",
    "support": "info@odoolearn.ir",
    "license": "LGPL-3",

    "depends": [
        "appointment",
        "odoolearn_general_calendar",
    ],
    "data": [],
    "installable": True,
    "application": False,
    "auto_install": False,
}
