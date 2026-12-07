# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

{
    "name": "OdooLearn Advanced Web Domain Widget | ویجت پیشرفته دامنه اودو ۲۰",
    "version": "20.0.2.0.1",
    "category": "Extra Tools",
    "summary": "ویجت پیشرفته انتخاب دامنه و فیلترهای رابطه‌ای (in / not in / date_filter) در اودو ۲۰",
    "sequence": 10,
    "author": "OdooLearn.ir | سینا محمدی",
    "website": "https://odoolearn.ir",
    "maintainer": "OdooLearn",
    "license": "LGPL-3",
    "description": """
ویجت پیشرفته دامنه وب برای Odoo 20 (OdooLearn Advanced Web Domain Widget)
==========================================================================
ارتقا و بهینه‌سازی شده برای اودو ۲۰ توسط اودولرن (https://odoolearn.ir)

این ماژول امکانات پیشرفته‌ای را به ویجت انتخاب دامنه (Domain Selector) در اودو ۲۰ اضافه می‌کند:
* انتخاب مستقیم رکوردها برای فیلدهای رابطه‌ای با عملگرهای in و not in
* پشتیبانی از فیلترهای تاریخ پویا (date_filter) شامل امروز، دیروز، هفته جاری، ماه جاری و بازه‌های نسبی
* پیش‌نمایش تعداد رکوردهای منطبق با دامنه به صورت آنی
* سازگار با محیط چندشرکتی (Multi-Company) و ماژول مدیریت دسترسی‌ها (Simplify Access Management)
    """,
    "depends": ["web"],
    "assets": {
        "web.assets_backend": [
            "advanced_web_domain_widget/static/src/tree_editor/*.js",
            "advanced_web_domain_widget/static/src/tree_editor/*.xml",
            "advanced_web_domain_widget/static/src/domain_selector/*.js",
            "advanced_web_domain_widget/static/src/domain_selector/*.xml",
            "advanced_web_domain_widget/static/src/domain_selector_dialog/*.js",
            "advanced_web_domain_widget/static/src/domain_selector_dialog/*.xml",
            "advanced_web_domain_widget/static/src/domain/*.js",
            "advanced_web_domain_widget/static/src/domain/*.xml",
            "advanced_web_domain_widget/static/src/model_field_selector/*.js",
            "advanced_web_domain_widget/static/src/model_field_selector/*.xml",
            "advanced_web_domain_widget/static/src/autocomplete/*",
            "advanced_web_domain_widget/static/src/record_selectors/*.js",
            "advanced_web_domain_widget/static/src/record_selectors/*.xml",
            "advanced_web_domain_widget/static/src/name_service.js",
        ],
    },
    "images": ["static/description/banner.png"],
    "application": True,
    "installable": True,
    "auto_install": False,
}
