# -*- coding: utf-8 -*-
# @author: OdooLearn (https://odoolearn.ir)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl.html).
{
    'name': "سامانه تقویم جامع و بومی شمسی (Jalali Calendar) | OdooLearn",
    'summary': "تقویم رسمی خورشیدی، انتخابگر پیشرفته تاریخ و سال مالی شمسی برای اودو ۲۰ (Enterprise & Community)",
    'description': """
سامانه تقویم جامع خورشیدی اودولرن (OdooLearn Persian Calendar)
=============================================================
طراحی و پیاده‌سازی شده به‌صورت اختصاصی برای **اودو ۲۰ (Enterprise و Community)** توسط تیم فنی و بومی‌سازی **اودولرن (https://odoolearn.ir)**.

ویژگی‌های کلیدی و تجاری ماژول:
------------------------------
* **هسته محاسباتی الگوریتمی مستقل (Zero External Libraries):**
  بدون نیاز به نصب بسته‌های جانبی پایتون (نظیر jdatetime)، محاسبات تقویم بر پایه الگوریتم بیرشک و کاملاً سازگار با سال‌های کبیسه و انطباق ۱۰۰٪ با تقویم رسمی کشور اجرا می‌شود.

* **انتخابگر پیشرفته و مدرن تاریخ و ساعت (Modern DateTimePicker):**
  - مجهز به دکمهٔ اختصاصی «✓ تایید» جهت اطمینان از صحت انتخاب کاربر پیش از اعمال در فرم‌ها.
  - پشتیبانی کامل از ثبت مرخصی‌های یک‌روزه و چندروزه بدون نیاز به تنظیمات پیچیده یا خطای معکوس بازه.
  - پرش سریع ماه و سال با ماتریس سال‌ها جهت انتخاب سریع تاریخ‌های تولد یا گذشته بدون نیاز به اسکرول طولانی.
  - نمایش هم‌زمان روز هفته، تاریخ شمسی و معادل دقیق میلادی در کارت فوتر.

* **ناوبری هوشمند در گاه‌شمار (Calendar Sidebar Integration):**
  تقویم سایدبار ناوبری به طور خودکار بدون دکمه‌های مزاحم ظاهر شده و با یک کلیک، نمای اصلی تقویم را سریعاً منتقل می‌کند.

* **پشتیبانی کامل از سال مالی شمسی و شماره‌گذاری اسناد (Fiscal Year & Sequences):**
  - امکان تعریف سال مالی از ۱ فروردین تا ۲۹/۳۰ اسفند در تنظیمات هر شرکت.
  - شماره‌گذاری خودکار و دقیق اسناد حسابداری، فاکتورها و پرداخت‌ها بر اساس سال و ماه خورشیدی.

* **شخصی‌سازی شرکتی (Multi-Company Ready):**
  امکان انتخاب نمایش ارقام به‌صورت فارسی (۱۴۰۵) یا انگلیسی (1405) و قابلیت فعال/غیرفعال‌سازی مجزا برای هر شرکت در ساختار چندشرکته.

* **حفظ یکپارچگی ساختار پایگاه داده (Zero DB Breakage):**
  تمامی مقادیر در دیتابیس به صورت استاندارد میلادی (UTC) ذخیره می‌شوند؛ بنابراین هیچ‌گونه تداخل با سایر ماژول‌ها، وب‌سرویس‌ها یا APIها ایجاد نمی‌شود.

توسعه و پشتیبانی تجاری:
-----------------------
* وب‌سایت رسمی: https://odoolearn.ir
* ایمیل پشتیبانی: info@odoolearn.ir
    """,
    'author': "OdooLearn | تیم توسعه و بومی‌سازی اودولرن",
    'website': "https://odoolearn.ir",
    'maintainer': "OdooLearn",
    'support': "info@odoolearn.ir",
    'category': 'Localization/Iran',
    'version': '20.0.1.0.0',
    'license': 'LGPL-3',

    'images': ['static/description/banner.png'],
    'depends': [
        'base',
        'web',
        'base_setup',
        'mail',
        'account',
        'calendar',
    ],
    'data': [
        'views/res_config_settings_views.xml',
        'views/account_move_views.xml',
        'views/calendar_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            ('before', 'web/static/lib/popper/popper.js', 'odoolearn_general_calendar/static/src/js/intl_datetimeformat_patch.js'),
            'odoolearn_general_calendar/static/src/js/jalali_utils.js',
            'odoolearn_general_calendar/static/src/js/persian_calendar_service.js',
            'odoolearn_general_calendar/static/src/js/luxon_jalali_patch.js',
            'odoolearn_general_calendar/static/src/js/formatter_patch.js',
            'odoolearn_general_calendar/static/src/js/datepicker/datetimepicker_service.js',
            'odoolearn_general_calendar/static/src/js/datepicker/datetime_field.js',
            'odoolearn_general_calendar/static/src/js/datepicker/datetime_picker.js',
            'odoolearn_general_calendar/static/src/js/search_model_patch.js',
            'odoolearn_general_calendar/static/src/js/calendar_model_patch.js',
            'odoolearn_general_calendar/static/src/js/calendar_common_renderer_patch.js',
            'odoolearn_general_calendar/static/src/js/calendar_controller_patch.js',
            'odoolearn_general_calendar/static/src/js/calendar_year_renderer_patch.js',
            'odoolearn_general_calendar/static/src/js/mail_message_date.js',
            'odoolearn_general_calendar/static/src/scss/datepicker.scss',
            'odoolearn_general_calendar/static/src/scss/calendar_common_renderer.scss',
            'odoolearn_general_calendar/static/src/scss/calendar_year_renderer.scss',
            'odoolearn_general_calendar/static/src/js/about_page.js',
            'odoolearn_general_calendar/static/src/xml/about_page.xml',
            'odoolearn_general_calendar/static/src/xml/datetime_picker.xml',
            'odoolearn_general_calendar/static/src/xml/datetime_field.xml',
        ],
        'web.assets_web_dark': [
            'odoolearn_general_calendar/static/src/scss/datepicker.dark.scss',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
