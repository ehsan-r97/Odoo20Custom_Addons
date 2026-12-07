# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import api, fields, models, _
from odoo.exceptions import UserError

from . import moadian_api, moadian_crypto


class ResCompany(models.Model):
    _inherit = 'res.company'

    moadian_enabled = fields.Boolean(
        string='فعال‌سازی سامانه مودیان',
        default=False,
        help='در صورت فعال‌سازی، قابلیت ارسال و استعلام صورتحساب الکترونیکی برای این شرکت فعال می‌شود.',
    )
    moadian_environment = fields.Selection([
        ('mock', 'شبیه‌ساز آفلاین (تست داخلی بدون اینترنت)'),
        ('sandbox', 'محیط آزمایشی سازمان امور مالیاتی (Sandbox)'),
        ('production', 'محیط عملیاتی و اصلی (Production)'),
    ], string='محیط ارتباطی سامانه مودیان', default='mock', required=True)

    moadian_fiscal_id = fields.Char(
        string='شناسه یکتای حافظه مالیاتی (۶ کاراکتر)',
        size=6,
        help='شناسه ۶ کاراکتری حافظه مالیاتی دریافت‌شده از کارپوشه سامانه مودیان (مثال: A12B34)',
    )
    moadian_economic_code = fields.Char(
        string='شماره اقتصادی مودی (فروشنده)',
        size=14,
        help='شماره اقتصادی ۱۴ رقمی (یا ۱۱ رقمی شناسه ملی برای اشخاص حقوقی)',
    )
    moadian_national_id = fields.Char(
        string='شناسه ملی / کد ملی مودی',
        size=11,
    )
    moadian_branch_code = fields.Char(
        string='کد شعبه فروشنده',
        size=4,
        default='0000',
        help='کد ۴ رقمی شعبه (برای شعبه مرکزی 0000 وارد شود)',
    )
    moadian_postal_code = fields.Char(
        string='کد پستی ۱۰ رقمی فروشنده',
        size=10,
    )

    moadian_private_key = fields.Text(
        string='کلید خصوصی مودی (Private Key PEM)',
        help='کلید خصوصی RSA (فرمت PEM) جهت امضای دیجیتال توکن‌ها و صورتحساب‌ها',
    )
    moadian_certificate = fields.Text(
        string='گواهی / کلید عمومی مودی (Certificate / Public Key PEM)',
        help='گواهی X.509 یا کلید عمومی متناظر با کلید خصوصی مودی',
    )
    moadian_tax_org_public_key = fields.Text(
        string='کلید عمومی سازمان امور مالیاتی (Tax Org Public Key PEM)',
        help='کلید عمومی رسمی سازمان امور مالیاتی جهت رمزنگاری JWE بسته‌های صورتحساب',
    )

    moadian_serial_sequence = fields.Integer(
        string='شمارنده سریال داخلی صورتحساب (inno)',
        default=1,
        help='شماره سریال افزایشی که برای تولید شماره منحصر به فرد مالیاتی ۲۲ کاراکتری استفاده می‌شود.',
    )
    moadian_auto_inquiry = fields.Boolean(
        string='استعلام خودکار وضعیت فاکتورها (Cron)',
        default=True,
        help='بررسی خودکار وضعیت فاکتورهای ارسال‌شده توسط زمان‌بند سیستم تا دریافت تاییدیه نهایی',
    )
    moadian_default_inty = fields.Selection([
        ('1', 'نوع اول (با اطلاعات کامل خریدار - B2B / B2G)'),
        ('2', 'نوع دوم (مصرف‌کننده نهایی - B2C)'),
        ('3', 'نوع سوم (صورتحساب دستگاه کارتخوان)'),
    ], string='نوع صورتحساب پیش‌فرض', default='1')

    moadian_default_inp = fields.Selection([
        ('1', 'الگوی ۱: فروش کالا و خدمات'),
        ('2', 'الگوی ۲: فروش ارزی'),
        ('3', 'الگوی ۳: صورتحساب طلا، جواهر و پلاتین'),
        ('4', 'الگوی ۴: قرارداد پیمانکاری'),
        ('5', 'الگوی ۵: قبوض خدماتی'),
        ('6', 'الگوی ۶: بلیط هواپیما'),
        ('7', 'الگوی ۷: صادرات'),
    ], string='الگوی صورتحساب پیش‌فرض', default='1')

    def _get_next_moadian_serial(self):
        """Atomically allocate and increment the internal invoice serial (inno) per company."""
        self.ensure_one()
        self.env.cr.execute(
            "SELECT moadian_serial_sequence FROM res_company WHERE id = %s FOR UPDATE",
            (self.id,),
        )
        row = self.env.cr.fetchone()
        current = (row[0] or 1) if row else 1
        self.env.cr.execute(
            "UPDATE res_company SET moadian_serial_sequence = %s WHERE id = %s",
            (current + 1, self.id),
        )
        self.invalidate_recordset(['moadian_serial_sequence'])
        return current

    def action_moadian_generate_test_keys(self):
        """Generate a 2048-bit RSA test keypair & certificate for Sandbox/Mock testing."""
        self.ensure_one()
        priv_pem, cert_pem, pub_pem = moadian_crypto.generate_test_rsa_keypair(
            common_name=self.name or 'OdooLearn Moadian'
        )
        vals = {
            'moadian_private_key': priv_pem,
            'moadian_certificate': cert_pem,
        }
        if not self.moadian_tax_org_public_key:
            vals['moadian_tax_org_public_key'] = pub_pem
        if not self.moadian_fiscal_id:
            vals['moadian_fiscal_id'] = 'A11B22'
        self.write(vals)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('تولید کلیدهای آزمایشی'),
                'message': _('جفت‌کلید RSA 2048-bit و گواهی تست با موفقیت تولید و ذخیره شد.'),
                'type': 'success',
                'sticky': False,
            },
        }

    def action_moadian_test_connection(self):
        """Test connection to Moadian API using configured credentials."""
        self.ensure_one()
        client = moadian_api.MoadianApiClient(self)
        try:
            res = client.get_fiscal_information()
        except Exception as e:
            raise UserError(_("خطا در برقراری ارتباط با سامانه مودیان:\n%s") % str(e))

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('تست اتصال سامانه مودیان'),
                'message': res.get('message', _('اتصال با موفقیت برقرار شد.')),
                'type': 'success',
                'sticky': False,
            },
        }
