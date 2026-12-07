# -*- coding: utf-8 -*-
# Part of odoolearn_ai_integration.
# Developed by Sina Mohammadi (https://odoolearn.ir)
{
    'name': 'OdooLearn AI Integration | اتصال هوش مصنوعی اودولرن (AvalAI & GapGPT)',
    'version': '20.0.1.0.0',
    'category': 'Productivity/Artificial Intelligence',
    'summary': 'اتصال هوش مصنوعی اودو ۲۰ به AvalAI و GapGPT بدون فیلترشکن، راست‌چین فارسی، گزارش‌گیری شمسی و مدل‌های DeepSeek',
    'description': """
ماژول جامع اتصال هوش مصنوعی به اودو ۲۰ (OdooLearn AI Integration)
==================================================================
توسعه داده شده توسط سینا محمدی (مدیر و مدرس سایت odoolearn.ir)

ویژگی‌های کلیدی و برجسته:
--------------------------
* اتصال بدون تحریم به هوش مصنوعی:
  - پشتیبانی همزمان از درگاه‌های هوش مصنوعی ایرانی AvalAI (اول آی‌آی) و GapGPT (گپ‌جی‌پی‌تی)
  - امکان تعریف Endpoint و سرورهای سفارشی OpenAI Compatible
  - انتخاب آسان سرویس‌دهنده و مدل در تنظیمات عمومی اودو

* راست‌چین کامل و نمایش چشم‌نواز زبان فارسی (Full RTL):
  - اصلاح جهت نمایش، ترازبندی راست‌چین و فونت متون در پنجره‌های چت، دستیار هوشمند و Chatter
  - قالب‌بندی استاندارد جداول با هدرهای مشخص، حاشیه‌ها و استایل مدرن
  - حفظ چپ‌چین (LTR) برای قطعه‌کدهای برنامه‌نویسی و کلمات انگلیسی

* گزارش‌گیری تجمیعی و دقیق فروش در تقویم شمسی (Jalali Sales Analytics):
  - ابزار اختصاصی دیتابیس برای دریافت فروش خالص، ناخالص، مالیات و مرجوعی‌ها در ماه‌های فروردین تا اسفند
  - استخراج پرفروش‌ترین کالاها بدون خطای محاسباتی مدل‌های زبانی

* مدیریت هوشمند خطاها به زبان فارسی:
  - ترجمه دقیق خطاهای کمبود شارژ، کلید نامعتبر، محدودیت درخواست (Rate Limit) و بار ترافیکی سرور

* سازگاری و تست شده روی Odoo 20.0 Enterprise و Community
    """,
    'author': 'Sina Mohammadi (odoolearn.ir)',
    'website': 'https://odoolearn.ir',
    'license': 'LGPL-3',
    'depends': ['ai', 'sale'],
    'data': [
        'data/ir_actions_server_data.xml',
        'views/res_config_settings_views.xml',
        'views/ai_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'odoolearn_ai_integration/static/src/scss/ai_chat_rtl.scss',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
    'auto_install': False,
}
