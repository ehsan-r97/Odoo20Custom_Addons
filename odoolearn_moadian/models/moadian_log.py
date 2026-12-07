# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import fields, models


class MoadianLog(models.Model):
    _name = 'moadian.log'
    _description = 'لاگ ارسال و استعلام سامانه مودیان'
    _order = 'id desc'

    company_id = fields.Many2one(
        'res.company',
        string='شرکت',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    move_id = fields.Many2one(
        'account.move',
        string='فاکتور',
        ondelete='cascade',
        index=True,
    )
    user_id = fields.Many2one(
        'res.users',
        string='کاربر مجری',
        default=lambda self: self.env.user,
        readonly=True,
    )
    action_type = fields.Selection([
        ('send', 'ارسال صورتحساب'),
        ('inquiry', 'استعلام وضعیت'),
        ('cancel', 'ابطال صورتحساب'),
    ], string='نوع عملیات', required=True, readonly=True)

    status = fields.Selection([
        ('sent', 'ارسال‌شده (در انتظار تایید)'),
        ('success', 'تایید نهایی'),
        ('failed', 'خطا / رد شده'),
    ], string='نتیجه', required=True, readonly=True)

    taxid = fields.Char(string='شماره مالیاتی ۲۲ کاراکتری', readonly=True, index=True)
    uid = fields.Char(string='شناسه پیگیری ارسال (UID)', readonly=True)
    reference_number = fields.Char(string='شماره پیگیری سامانه (Reference)', readonly=True, index=True)
    request_payload = fields.Text(string='محتوای ارسالی (JSON)', readonly=True)
    response_payload = fields.Text(string='پاسخ سامانه مودیان', readonly=True)
    error_message = fields.Text(string='پیام خطا / هشدار', readonly=True)
