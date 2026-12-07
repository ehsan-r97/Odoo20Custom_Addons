# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

{
    'name': 'OdooLearn Simplify Access Management | مدیریت جامع دسترسی‌ها در اودو ۲۰',
    'version': '20.0.2.0.2',
    'sequence': 5,
    'author': 'OdooLearn.ir | سینا محمدی',
    'website': 'https://odoolearn.ir',
    'maintainer': 'OdooLearn',
    'license': 'LGPL-3',
    'category': 'Services',
    'summary': 'مدیریت متمرکز و ساده دسترسی کاربران به مدل‌ها، فیلدها، منوها، دکمه‌ها، گزارش‌ها، ویوها و چتر در اودو ۲۰',
    'description': """
ماژول جامع مدیریت دسترسی‌ها برای Odoo 20 (OdooLearn Simplify Access Management)
================================================================================
ارتقا و بهینه‌سازی شده برای ساختار جدید دسترسی‌های اودو ۲۰ (ir.access و OWL 2) توسط اودولرن (https://odoolearn.ir)

ویژگی‌های کلیدی:
----------------
* مدیریت یکپارچه دسترسی کاربران در یک پنل متمرکز بدون نیاز به درگیری با پیچیدگی‌های فنی Record Rules
* تبدیل کامل کاربر به حالت فقط‌خواندنی (Read-Only) در کل سیستم یا شرکت‌های مشخص
* محدودسازی دسترسی مدل‌ها (خواندن، ایجاد، ویرایش، حذف) همراه با دامنه رکوردها (Domain)
* مخفی‌سازی یا فقط‌خواندنی کردن فیلدهای دلخواه در هر مدل
* مخفی‌سازی منوها و زیرمنوهای دلخواه برای کاربران انتخاب‌شده
* مخفی‌سازی دکمه‌ها، تب‌ها (Pages)، ویوها (List, Form, Kanban, Calendar, Pivot, Graph) و اکشن‌ها/گزارش‌ها
* مخفی‌سازی فیلترها و گزینه‌های Group By در نوار جستجو
* کنترل کامل چتر (Chatter): مخفی‌سازی دکمه‌های ارسال پیام، ثبت یادداشت (Log Note) و فعالیت (Activity)
* غیرفعال‌سازی امکان ورود (Disable Login) برای کاربران مشخص
* پشتیبانی کامل از چندشرکتی (Multi-Company) و سازگار با Odoo 20 Community & Enterprise
    """,
    'images': ['static/description/banner.png'],
    'data': [
        'security/res_groups.xml',
        'security/ir.access.csv',
        'data/view_data.xml',
        'views/access_management_view.xml',
        'views/res_users_view.xml',
        'views/store_model_nodes_view.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'simplify_access_management/static/src/js/action_menus.js',
            'simplify_access_management/static/src/js/hide_chatter.js',
            'simplify_access_management/static/src/js/cog_menu.js',
            'simplify_access_management/static/src/js/list_spreadsheet.js',
            'simplify_access_management/static/src/js/form_controller.js',
            'simplify_access_management/static/src/xml/mailChatter.xml',
            'simplify_access_management/static/src/js/model_field_selector.js',
            'simplify_access_management/static/src/js/search_bar_menu.js',
            'simplify_access_management/static/src/js/custom_group_by_item.js',
            'simplify_access_management/static/src/xml/custom_group_by_item.xml',
        ],
    },
    'depends': ['base', 'mail', 'web', 'advanced_web_domain_widget'],
    'post_init_hook': 'post_install_action_dup_hook',
    'application': True,
    'installable': True,
    'auto_install': False,
}
