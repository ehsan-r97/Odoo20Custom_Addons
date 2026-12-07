# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import api, fields, models, _


class OdooLearnIranAccountingTutorial(models.Model):
    _name = 'odoolearn.iran.accounting.tutorial'
    _description = 'OdooLearn Iran Accounting Visual Tutorial and Guide'
    _check_company_auto = True

    name = fields.Char(string='Tutorial Title', default=lambda self: _('آموزش تصویری و راهنمای جامع حسابداری ایران در Odoo 20'))
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, required=True)
    tutorial_html = fields.Html(string='محتوای آموزشی تصویری', compute='_compute_tutorial_html', sanitize=False)

    @api.model
    def action_open_tutorial(self):
        """Finds or creates the tutorial record for current company and opens it cleanly in form view."""
        company = self.env.company
        tutorial = self.search([('company_id', '=', company.id)], limit=1)
        if not tutorial:
            tutorial = self.sudo().create({
                'company_id': company.id,
                'name': _('آموزش تصویری و راهنمای جامع حسابداری ایران - %s', company.name),
            })
        return {
            'type': 'ir.actions.act_window',
            'name': _('آموزش تصویری حسابداری ایران'),
            'res_model': 'odoolearn.iran.accounting.tutorial',
            'res_id': tutorial.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_open_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('ویزارد پیکربندی حسابداری ایران'),
            'res_model': 'odoolearn.iran.accounting.setup.wizard',
            'view_mode': 'form',
            'target': 'new',
        }

    def action_open_dashboard(self):
        return self.env['odoolearn.iran.accounting.dashboard'].action_open_company_dashboard()

    def action_open_coa(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('درخت حساب‌ها (Chart of Accounts)'),
            'res_model': 'account.account',
            'view_mode': 'list,form',
            'domain': [('company_id', '=', self.company_id.id)],
            'target': 'current',
        }

    def action_open_journals(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('دفاتر روزنامه حسابداری (Journals)'),
            'res_model': 'account.journal',
            'view_mode': 'list,form',
            'domain': [('company_id', '=', self.company_id.id)],
            'target': 'current',
        }

    def action_open_invoices(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('فاکتورهای فروش مشتریان'),
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('move_type', '=', 'out_invoice'), ('company_id', '=', self.company_id.id)],
            'target': 'current',
        }

    def action_open_blog(self):
        return {
            'type': 'ir.actions.act_url',
            'url': 'https://odoolearn.ir/blog/4/odoo-9',
            'target': 'new',
        }

    @api.depends('company_id')
    def _compute_tutorial_html(self):
        for rec in self:
            rec.tutorial_html = """
<div style="direction: rtl; text-align: right; font-family: 'Vazirmatn', 'IRANSans', system-ui, -apple-system, sans-serif; color: #1e293b; max-width: 1200px; margin: 0 auto; padding: 20px 10px;">

    <!-- HERO HEADER BANNER -->
    <div style="background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 50%, #0d9488 100%); border-radius: 18px; padding: 36px 30px; color: #ffffff; box-shadow: 0 10px 25px -5px rgba(30, 58, 138, 0.3); margin-bottom: 30px; position: relative; overflow: hidden;">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 20px;">
            <div>
                <span style="background: rgba(255,255,255,0.2); backdrop-filter: blur(8px); padding: 6px 14px; border-radius: 20px; font-size: 13px; font-weight: 600; display: inline-block; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.3);">
                    🎓 مرجع تخصصی بومی‌سازی مالی ERP Odoo 20
                </span>
                <h1 style="font-size: 26px; font-weight: 800; margin: 0 0 10px 0; line-height: 1.4; color: #ffffff;">
                    آموزش جامع و راهنمای تصویری حسابداری ایران در Odoo 20
                </h1>
                <p style="font-size: 15px; margin: 0; opacity: 0.92; line-height: 1.7; max-width: 800px;">
                    راهنمای عملی و گام‌به‌گام استقرار کدینگ استاندارد، سال مالی شمسی، ریال بدون اعشار، فاکتورهای رسمی با ارزش افزوده ۱۰٪، اسناد تجاری و چک‌ها، و داشبورد پایش سلامت مالی.
                </p>
                <div style="margin-top: 15px; font-size: 13px; opacity: 0.85;">
                    ✍️ نویسنده: <strong>سینا محمدی</strong> (مدرس و مدیر OdooLearn.ir) &nbsp;|&nbsp; 🏷️ نسخه ماژول: <strong>20.0.1.0.0</strong> &nbsp;|&nbsp; ⏱️ زمان مطالعه: <strong>۱۰ دقیقه</strong>
                </div>
            </div>
            <div>
                <a href="https://odoolearn.ir/blog/4/odoo-9" target="_blank" style="background: #ffffff; color: #1e3a8a; text-decoration: none; padding: 12px 22px; border-radius: 10px; font-weight: 700; font-size: 14px; display: inline-flex; align-items: center; gap: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); transition: transform 0.2s;">
                    🌐 مشاهده مقاله اصلی در OdooLearn.ir
                </a>
            </div>
        </div>
    </div>

    <!-- QUICK NAVIGATION PILLS -->
    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px 20px; margin-bottom: 35px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center;">
        <span style="font-weight: 700; font-size: 14px; color: #475569; margin-left: 10px;">📌 دسترسی سریع به سرفصل‌ها:</span>
        <a href="#step1" style="background: #ffffff; border: 1px solid #cbd5e1; color: #334155; text-decoration: none; padding: 6px 14px; border-radius: 8px; font-size: 13px; font-weight: 600;">۱. تفاوت‌های کلیدی</a>
        <a href="#step2" style="background: #ffffff; border: 1px solid #cbd5e1; color: #334155; text-decoration: none; padding: 6px 14px; border-radius: 8px; font-size: 13px; font-weight: 600;">۲. داشبورد سلامت</a>
        <a href="#step3" style="background: #ffffff; border: 1px solid #cbd5e1; color: #334155; text-decoration: none; padding: 6px 14px; border-radius: 8px; font-size: 13px; font-weight: 600;">۳. درخت حساب‌ها و ۸ گروه</a>
        <a href="#step4" style="background: #ffffff; border: 1px solid #cbd5e1; color: #334155; text-decoration: none; padding: 6px 14px; border-radius: 8px; font-size: 13px; font-weight: 600;">۴. فاکتور رسمی و ارزش افزوده</a>
        <a href="#step5" style="background: #ffffff; border: 1px solid #cbd5e1; color: #334155; text-decoration: none; padding: 6px 14px; border-radius: 8px; font-size: 13px; font-weight: 600;">۵. چرخه چک‌های تجاری</a>
        <a href="#step6" style="background: #ffffff; border: 1px solid #cbd5e1; color: #334155; text-decoration: none; padding: 6px 14px; border-radius: 8px; font-size: 13px; font-weight: 600;">۶. تراز آزمایشی و بستن سال</a>
    </div>

    <!-- SECTION 1: KEY DIFFERENCES -->
    <div id="step1" style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 26px; margin-bottom: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 18px;">
            <div style="background: #dbeafe; color: #1e40af; width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800;">۱</div>
            <h2 style="font-size: 20px; font-weight: 800; color: #0f172a; margin: 0;">چرا بومی‌سازی حسابداری Odoo 20 برای شرکت‌های ایرانی ضروری است؟</h2>
        </div>
        <p style="font-size: 14.5px; line-height: 1.8; color: #475569; margin-bottom: 20px;">
            سیستم ERP قدرتمند <strong>Odoo 20</strong> به طور پیش‌فرض بر مبنای استانداردهای بین‌المللی (IFRS/GAAP) طراحی شده است. استفاده مستقیم از آن در ایران نیازمند انطباق دقیق با قوانین مالیاتی، بانکی و حسابرسی کشور است:
        </p>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px;">
            <div style="background: #f8fafc; border-right: 4px solid #3b82f6; padding: 14px 16px; border-radius: 8px;">
                <div style="font-weight: 700; color: #1e3a8a; margin-bottom: 6px;">📅 سال مالی شمسی (۲۹ اسفند)</div>
                <div style="font-size: 13px; color: #64748b; line-height: 1.6;">بستن دوره مالی بر روی ۲۰ مارس (۲۹ اسفند) به جای ۳۱ دسامبر میلادی و ایجاد دوره‌های مالیاتی ۴ گانه فصلی.</div>
            </div>
            <div style="background: #f8fafc; border-right: 4px solid #10b981; padding: 14px 16px; border-radius: 8px;">
                <div style="font-weight: 700; color: #065f46; margin-bottom: 6px;">💰 ریال ایران بدون اعشار (IRR 0-Decimals)</div>
                <div style="font-size: 13px; color: #64748b; line-height: 1.6;">حذف صفرهای بی‌معنی اعشار بعد از ممیز در ارقام ریالی فاکتورها، سندها و گزارش‌های ترازنامه.</div>
            </div>
            <div style="background: #f8fafc; border-right: 4px solid #f59e0b; padding: 14px 16px; border-radius: 8px;">
                <div style="font-weight: 700; color: #92400e; margin-bottom: 6px;">🧾 تفکیک مالیات ارزش افزوده ۱۰٪</div>
                <div style="font-size: 13px; color: #64748b; line-height: 1.6;">تنظیم نرخ ۱۰٪ قانون جدید مالیات بر ارزش افزوده و نگاشت خودکار اقلام معاف و صادراتی نرخ صفر.</div>
            </div>
            <div style="background: #f8fafc; border-right: 4px solid #8b5cf6; padding: 14px 16px; border-radius: 8px;">
                <div style="font-weight: 700; color: #5b21b6; margin-bottom: 6px;">📑 ژورنال‌های چک اسناد تجاری</div>
                <div style="font-size: 13px; color: #64748b; line-height: 1.6;">دفاتر اختصاصی چک‌های دریافتنی (CHQR)، چک‌های پرداختنی (CHQP) و تسعیر ارز (EXCH).</div>
            </div>
        </div>
    </div>

    <!-- SECTION 2: HEALTH DASHBOARD WITH SCREENSHOT -->
    <div id="step2" style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 26px; margin-bottom: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 15px; margin-bottom: 18px;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div style="background: #dcfce7; color: #166534; width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800;">۲</div>
                <div>
                    <h2 style="font-size: 20px; font-weight: 800; color: #0f172a; margin: 0;">داشبورد پایش وضعیت سلامت حسابداری (Diagnostic Dashboard)</h2>
                    <span style="font-size: 13px; color: #64748b;">بررسی لحظه‌ای و خودکار ۱۰ شاخص حیاتی بدون نیاز به بررسی دستی</span>
                </div>
            </div>
            <span style="background: #dcfce7; color: #15803d; font-size: 13px; font-weight: 700; padding: 6px 14px; border-radius: 20px; border: 1px solid #86efac;">🟢 وضعیت سیستم: ۱۰۰٪ منطبق</span>
        </div>

        <p style="font-size: 14.5px; line-height: 1.8; color: #475569; margin-bottom: 20px;">
            داشبورد سلامت OdooLearn به صورت هوشمند وضعیت کلیه سرفصل‌های مالی را بررسی نموده و در صورت مغایرت یا نقص تنظیمات، به صورت آنی هشدار می‌دهد:
        </p>

        <!-- SCREENSHOT CONTAINER -->
        <div style="border: 1px solid #cbd5e1; border-radius: 14px; overflow: hidden; background: #0f172a; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.15); margin-bottom: 22px;">
            <div style="background: #1e293b; padding: 10px 16px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #334155;">
                <div style="display: flex; gap: 8px; align-items: center;">
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #ef4444;"></div>
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #f59e0b;"></div>
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #10b981;"></div>
                    <span style="color: #cbd5e1; font-size: 12px; margin-right: 12px; font-family: monospace;">Iran Accounting Health Monitor - Odoo 20</span>
                </div>
                <span style="color: #94a3b8; font-size: 12px;">تصویر شماره ۱: نمای واقعی داشبورد سلامت</span>
            </div>
            <img src="/odoolearn_iran_accounting_setup/static/src/img/tutorial_dashboard.svg" alt="اسکرین‌شات داشبورد سلامت حسابداری اودو ۲۰" style="width: 100%; display: block; border: 0;" />
        </div>

        <div style="background: #eff6ff; border-radius: 10px; padding: 14px 18px; border: 1px solid #bfdbfe; font-size: 13.5px; color: #1e40af; line-height: 1.7;">
            💡 <strong>راهنما:</strong> برای مشاهده داشبورد لایو سیستم خود، از منوی <em>پیکربندی حسابداری &gt; حسابداری ایران &gt; داشبورد پایش وضعیت</em> استفاده کنید. تمامی نشانگرهای ده‌گانه باید به رنگ 🟢 سبز باشند.
        </div>
    </div>

    <!-- SECTION 3: CHART OF ACCOUNTS WITH SCREENSHOT -->
    <div id="step3" style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 26px; margin-bottom: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 15px; margin-bottom: 18px;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div style="background: #fef3c7; color: #92400e; width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800;">۳</div>
                <div>
                    <h2 style="font-size: 20px; font-weight: 800; color: #0f172a; margin: 0;">ساختار استاندارد درخت حساب‌ها و ۸ گروه حسابداری ایران</h2>
                    <span style="font-size: 13px; color: #64748b;">کدینگ استاندارد ۶ رقمی، معین‌های دقیق و پشتیبانی از تفصیلی شناور</span>
                </div>
            </div>
            <span style="background: #f1f5f9; color: #334155; font-size: 13px; font-weight: 600; padding: 6px 14px; border-radius: 20px; border: 1px solid #cbd5e1;">۱۰۰ حساب کل و معین استقرار یافته</span>
        </div>

        <p style="font-size: 14.5px; line-height: 1.8; color: #475569; margin-bottom: 20px;">
            ماژول حسابداری ایران ساختار سلسله‌مراتبی حساب‌ها را بر اساس استانداردهای سازمان حسابرسی در ۸ طبقه اصلی سازماندهی می‌کند:
        </p>

        <!-- SCREENSHOT CONTAINER -->
        <div style="border: 1px solid #cbd5e1; border-radius: 14px; overflow: hidden; background: #0f172a; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.15); margin-bottom: 22px;">
            <div style="background: #1e293b; padding: 10px 16px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #334155;">
                <div style="display: flex; gap: 8px; align-items: center;">
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #ef4444;"></div>
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #f59e0b;"></div>
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #10b981;"></div>
                    <span style="color: #cbd5e1; font-size: 12px; margin-right: 12px; font-family: monospace;">Chart of Accounts &amp; 8 Main Groups (Odoo 20)</span>
                </div>
                <span style="color: #94a3b8; font-size: 12px;">تصویر شماره ۲: ساختار ۸ گروه استاندارد کدینگ ایران</span>
            </div>
            <img src="/odoolearn_iran_accounting_setup/static/src/img/tutorial_coa.svg" alt="درخت حساب‌ها و ۸ گروه حسابداری ایران در اودو ۲۰" style="width: 100%; display: block; border: 0;" />
        </div>

        <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse; font-size: 13px; text-align: right; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px;">
                <thead>
                    <tr style="background: #f8fafc; border-bottom: 2px solid #cbd5e1; color: #1e293b;">
                        <th style="padding: 10px 14px;">کد گروه</th>
                        <th style="padding: 10px 14px;">نام گروه استاندارد</th>
                        <th style="padding: 10px 14px;">ماهیت حساب</th>
                        <th style="padding: 10px 14px;">نمونه حساب‌های کل و معین</th>
                    </tr>
                </thead>
                <tbody>
                    <tr style="border-bottom: 1px solid #f1f5f9;"><td style="padding: 9px 14px; font-weight: 700; color: #2563eb;">گروه ۱۱</td><td style="padding: 9px 14px;">دارایی‌های جاری</td><td style="padding: 9px 14px; color: #16a34a;">بدهکار</td><td style="padding: 9px 14px; color: #64748b;">موجودی نقد و بانک، صندوق، اسناد دریافتنی، حساب‌های دریافتنی تجاری، موجودی کالا</td></tr>
                    <tr style="border-bottom: 1px solid #f1f5f9;"><td style="padding: 9px 14px; font-weight: 700; color: #2563eb;">گروه ۱۲</td><td style="padding: 9px 14px;">دارایی‌های غیرجاری</td><td style="padding: 9px 14px; color: #16a34a;">بدهکار</td><td style="padding: 9px 14px; color: #64748b;">دارایی‌های ثابت مشهود، ماشین‌آلات، تجهیزات، استهلاک انباشته</td></tr>
                    <tr style="border-bottom: 1px solid #f1f5f9;"><td style="padding: 9px 14px; font-weight: 700; color: #dc2626;">گروه ۲۱</td><td style="padding: 9px 14px;">بدهی‌های جاری</td><td style="padding: 9px 14px; color: #dc2626;">بستانکار</td><td style="padding: 9px 14px; color: #64748b;">اسناد پرداختنی تجاری، حساب‌های پرداختنی، مالیات بر ارزش افزوده پرداختنی، حقوق پرداختنی</td></tr>
                    <tr style="border-bottom: 1px solid #f1f5f9;"><td style="padding: 9px 14px; font-weight: 700; color: #dc2626;">گروه ۲۲</td><td style="padding: 9px 14px;">بدهی‌های بلندمدت</td><td style="padding: 9px 14px; color: #dc2626;">بستانکار</td><td style="padding: 9px 14px; color: #64748b;">تسهیلات مالی دریافتی بلندمدت، ذخیره مزایای پایان خدمت کارکنان</td></tr>
                    <tr style="border-bottom: 1px solid #f1f5f9;"><td style="padding: 9px 14px; font-weight: 700; color: #7c3aed;">گروه ۳۱</td><td style="padding: 9px 14px;">حقوق صاحبان سهام (سرمایه)</td><td style="padding: 9px 14px; color: #dc2626;">بستانکار</td><td style="padding: 9px 14px; color: #64748b;">سرمایه ثبت شده، اندوخته قانونی، سود (زیان) انباشته</td></tr>
                    <tr style="border-bottom: 1px solid #f1f5f9;"><td style="padding: 9px 14px; font-weight: 700; color: #059669;">گروه ۴۱</td><td style="padding: 9px 14px;">درآمدها و فروش</td><td style="padding: 9px 14px; color: #dc2626;">بستانکار</td><td style="padding: 9px 14px; color: #64748b;">فروش کالا و محصولات، درآمد ارائه خدمات فنی، برگشت از فروش و تخفیفات</td></tr>
                    <tr style="border-bottom: 1px solid #f1f5f9;"><td style="padding: 9px 14px; font-weight: 700; color: #ea580c;">گروه ۵۱</td><td style="padding: 9px 14px;">بهای تمام شده کالای فروش‌رفته</td><td style="padding: 9px 14px; color: #16a34a;">بدهکار</td><td style="padding: 9px 14px; color: #64748b;">بهای تمام شده کالای آماده برای فروش، بهای مواد مصرفی و خدمات پیمانکاری</td></tr>
                    <tr><td style="padding: 9px 14px; font-weight: 700; color: #b45309;">گروه ۶۱</td><td style="padding: 9px 14px;">هزینه‌های عملیاتی و اداری</td><td style="padding: 9px 14px; color: #16a34a;">بدهکار</td><td style="padding: 9px 14px; color: #64748b;">هزینه‌های حقوق و دستمزد، اجاره، تبلیغات، استهلاک و هزینه‌های مالی</td></tr>
                </tbody>
            </table>
        </div>
    </div>

    <!-- SECTION 4: OFFICIAL INVOICE & TAXES WITH SCREENSHOT -->
    <div id="step4" style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 26px; margin-bottom: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 15px; margin-bottom: 18px;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div style="background: #fce7f3; color: #be185d; width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800;">۴</div>
                <div>
                    <h2 style="font-size: 20px; font-weight: 800; color: #0f172a; margin: 0;">صدور فاکتور رسمی فروش و محاسبه مالیات ارزش افزوده ۱۰٪</h2>
                    <span style="font-size: 13px; color: #64748b;">محاسبه خودکار مالیات بر ارزش افزوده، تفکیک اقلام مشمول، معاف ماده ۹ و صادرات</span>
                </div>
            </div>
            <span style="background: #fdf2f8; color: #be185d; font-size: 13px; font-weight: 600; padding: 6px 14px; border-radius: 20px; border: 1px solid #fbcfe8;">قانون دائمی مالیات ارزش افزوده</span>
        </div>

        <p style="font-size: 14.5px; line-height: 1.8; color: #475569; margin-bottom: 20px;">
            در Odoo 20، هنگام ثبت فاکتور مشتری، سیستم به صورت خودکار ۱۰٪ مالیات بر ارزش افزوده را به تفکیک محاسبه کرده و سرفصل بدهکار حساب دریافتنی تجاری و بستانکار فروش و مالیات پرداختنی را سند می‌زند:
        </p>

        <!-- SCREENSHOT CONTAINER -->
        <div style="border: 1px solid #cbd5e1; border-radius: 14px; overflow: hidden; background: #0f172a; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.15); margin-bottom: 22px;">
            <div style="background: #1e293b; padding: 10px 16px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #334155;">
                <div style="display: flex; gap: 8px; align-items: center;">
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #ef4444;"></div>
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #f59e0b;"></div>
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #10b981;"></div>
                    <span style="color: #cbd5e1; font-size: 12px; margin-right: 12px; font-family: monospace;">Customer Official Tax Invoice &amp; 10% VAT</span>
                </div>
                <span style="color: #94a3b8; font-size: 12px;">تصویر شماره ۳: فاکتور رسمی مشتری همراه با محاسبه ۱۰٪ ارزش افزوده و وضعیت پرداخت شده</span>
            </div>
            <img src="/odoolearn_iran_accounting_setup/static/src/img/tutorial_invoice.svg" alt="فاکتور رسمی فروش اودو ۲۰ با مالیات ارزش افزوده ۱۰ درصد" style="width: 100%; display: block; border: 0;" />
        </div>

        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px;">
            <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px;">
                <div style="font-weight: 700; color: #1e293b; margin-bottom: 6px;">📌 سند حسابداری اتوماتیک فاکتور فروش:</div>
                <div style="font-size: 12.5px; color: #475569; font-family: monospace; line-height: 1.8;">
                    <strong>بدهکار:</strong> ۱۱۰۱۰۱ - حساب‌های دریافتنی تجاری مشتریان<br/>
                    <strong>بستانکار:</strong> ۴۱۰۱۰۱ - فروش کالا و محصولات داخلی<br/>
                    <strong>بستانکار:</strong> ۲۱۰۴۰۱ - مالیات بر ارزش افزوده پرداختنی (۱۰٪)
                </div>
            </div>
            <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px;">
                <div style="font-weight: 700; color: #1e293b; margin-bottom: 6px;">🌍 موقعیت‌های مالیاتی (Fiscal Positions):</div>
                <div style="font-size: 13px; color: #475569; line-height: 1.7;">
                    برای مشتریان صادرکننده یا اقلام خوراکی و کشاورزی معاف، کافی است در تب اطلاعات دیگر فاکتور، موقعیت مالیاتی را روی <strong>«اقلام معاف از مالیات (ماده ۹)»</strong> یا <strong>«صادرات کالا و خدمات (نرخ صفر)»</strong> قرار دهید تا نرخ مالیات به صورت اتوماتیک ۰٪ منظور شود.
                </div>
            </div>
        </div>
    </div>

    <!-- SECTION 5: COMMERCIAL CHEQUES CYCLE WITH SCREENSHOT -->
    <div id="step5" style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 26px; margin-bottom: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 15px; margin-bottom: 18px;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div style="background: #e0e7ff; color: #3730a3; width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800;">۵</div>
                <div>
                    <h2 style="font-size: 20px; font-weight: 800; color: #0f172a; margin: 0;">چرخه اسناد دریافتنی و پرداختنی تجاری (مدیریت چک‌ها)</h2>
                    <span style="font-size: 13px; color: #64748b;">ثبت چک صیادی، واگذاری به بانک در جریان وصول، وصول قطعی و واخواست</span>
                </div>
            </div>
            <span style="background: #e0e7ff; color: #3730a3; font-size: 13px; font-weight: 600; padding: 6px 14px; border-radius: 20px; border: 1px solid #c7d2fe;">ژورنال‌های CHQR و CHQP</span>
        </div>

        <p style="font-size: 14.5px; line-height: 1.8; color: #475569; margin-bottom: 20px;">
            در بازار ایران بخش عمده مبادلات با اسناد تجاری مدت‌دار (چک صیادی) انجام می‌شود. ماژول برای ثبت این چرخه، دفاتر اختصاصی و معین‌های چندمرحله‌ای ایجاد می‌نماید:
        </p>

        <!-- SCREENSHOT CONTAINER -->
        <div style="border: 1px solid #cbd5e1; border-radius: 14px; overflow: hidden; background: #0f172a; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.15); margin-bottom: 22px;">
            <div style="background: #1e293b; padding: 10px 16px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #334155;">
                <div style="display: flex; gap: 8px; align-items: center;">
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #ef4444;"></div>
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #f59e0b;"></div>
                    <div style="width: 12px; height: 12px; border-radius: 50%; background: #10b981;"></div>
                    <span style="color: #cbd5e1; font-size: 12px; margin-right: 12px; font-family: monospace;">Commercial Cheque Lifecycle Workflow</span>
                </div>
                <span style="color: #94a3b8; font-size: 12px;">تصویر شماره ۴: فلوچارت مراحل گردش چک تجاری تا وصول بانکی</span>
            </div>
            <img src="/odoolearn_iran_accounting_setup/static/src/img/tutorial_cheque.svg" alt="چرخه مدیریت چک‌های دریافتنی و پرداختنی در اودو ۲۰" style="width: 100%; display: block; border: 0;" />
        </div>

        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px;">
            <div style="background: #f8fafc; border-top: 3px solid #3b82f6; padding: 14px; border-radius: 8px;">
                <div style="font-weight: 700; color: #1e3a8a; margin-bottom: 4px;">گام اول: دریافت چک</div>
                <div style="font-size: 12.5px; color: #64748b; line-height: 1.6;">بدهکار: اسناد دریافتنی نزد صندوق (۱۱۰۱۰۲)<br/>بستانکار: حساب دریافتنی تجاری مشتری (۱۱۰۱۰۱)</div>
            </div>
            <div style="background: #f8fafc; border-top: 3px solid #f59e0b; padding: 14px; border-radius: 8px;">
                <div style="font-weight: 700; color: #92400e; margin-bottom: 4px;">گام دوم: واگذاری به بانک</div>
                <div style="font-size: 12.5px; color: #64748b; line-height: 1.6;">بدهکار: اسناد در جریان وصول بانکی (۱۱۰۱۰۳)<br/>بستانکار: اسناد دریافتنی نزد صندوق (۱۱۰۱۰۲)</div>
            </div>
            <div style="background: #f8fafc; border-top: 3px solid #10b981; padding: 14px; border-radius: 8px;">
                <div style="font-weight: 700; color: #065f46; margin-bottom: 4px;">گام سوم: وصول نهایی</div>
                <div style="font-size: 12.5px; color: #64748b; line-height: 1.6;">بدهکار: حساب جاری بانک پاسارگاد (۱۱۰۲۰۱)<br/>بستانکار: اسناد در جریان وصول بانکی (۱۱۰۱۰۳)</div>
            </div>
        </div>
    </div>

    <!-- SECTION 6: TRIAL BALANCE & YEAR-END -->
    <div id="step6" style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 26px; margin-bottom: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 15px; margin-bottom: 18px;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div style="background: #ccfbf1; color: #115e59; width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800;">۶</div>
                <div>
                    <h2 style="font-size: 20px; font-weight: 800; color: #0f172a; margin: 0;">تراز آزمایشی، بستن سال مالی و گزارش‌های قانونی</h2>
                    <span style="font-size: 13px; color: #64748b;">تراز ۴ ستونی و ۸ ستونی دقیق با تراز صفر (Balance Variance = 0)</span>
                </div>
            </div>
            <span style="background: #ccfbf1; color: #0f766e; font-size: 13px; font-weight: 600; padding: 6px 14px; border-radius: 20px; border: 1px solid #99f6e4;">انطباق ۱۰۰٪ ترازنامه</span>
        </div>

        <p style="font-size: 14.5px; line-height: 1.8; color: #475569; margin-bottom: 16px;">
            با ثبت دقیق تراکنش‌های فروش، خرید، بانک و انبار در ماژول حسابداری ایران، کلیه گزارش‌های تراز آزمایشی (Trial Balance)، صورت سود و زیان (P&amp;L) و ترازنامه مالی بدون هیچ مغایرتی آماده استخراج در فرمت اکسل و PDF جهت ارائه به اداره امور مالیاتی و ممیزان سازمان تامین اجتماعی می‌باشند.
        </p>

        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px 20px; margin-bottom: 20px;">
            <h4 style="font-size: 15px; font-weight: 700; color: #1e293b; margin: 0 0 10px 0;">🏁 چک‌لیست پایان سال مالی (۲۹ اسفند):</h4>
            <ul style="margin: 0; padding-right: 20px; font-size: 13.5px; color: #475569; line-height: 2;">
                <li>ثبت سند استهلاک انباشته دارایی‌های ثابت مشهود (حساب ۶۱۰۴۰۱ به ۱۲۰۲۰۱)</li>
                <li>ثبت سند تسعیر نرخ ارز پایان سال در ژورنال تسعیر (EXCH)</li>
                <li>بستن حساب‌های موقت درآمد و هزینه به حساب خلاصه سود و زیان (۳۱۰۲۰۱)</li>
                <li>انتقال مانده سود و زیان به حساب سود (زیان) انباشته (۳۱۰۲۰۲) با ژورنال بستن حساب‌ها (CLOSE)</li>
            </ul>
        </div>
    </div>

    <!-- FOOTER CALL TO ACTION BANNER -->
    <div style="background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); border-radius: 16px; padding: 30px; color: #ffffff; text-align: center; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.2);">
        <h3 style="font-size: 22px; font-weight: 800; margin: 0 0 10px 0; color: #ffffff;">آموزش و یادگیری بیشتر در مدرسه اودو ایران (OdooLearn.ir)</h3>
        <p style="font-size: 14.5px; color: #cbd5e1; max-width: 750px; margin: 0 auto 20px auto; line-height: 1.8;">
            برای آموزش‌های ویدیویی تخصصی، دوره‌های استقرار سازمانی، توسعه ماژول‌های اختصاصی Odoo 20 و دریافت پشتیبانی فنی با کارشناسان رسمی OdooLearn در ارتباط باشید.
        </p>
        <div style="display: flex; justify-content: center; gap: 15px; flex-wrap: wrap;">
            <a href="https://odoolearn.ir/blog/4/odoo-9" target="_blank" style="background: #3b82f6; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 8px; font-weight: 700; font-size: 14px; box-shadow: 0 4px 12px rgba(59, 130, 246, 0.4);">
                📖 مطالعه مقاله آموزشی در وبلاگ
            </a>
            <a href="https://odoolearn.ir" target="_blank" style="background: rgba(255,255,255,0.1); color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 8px; font-weight: 700; font-size: 14px; border: 1px solid rgba(255,255,255,0.2);">
                🏠 صفحه اصلی وب‌سایت OdooLearn.ir
            </a>
        </div>
    </div>

</div>
"""
