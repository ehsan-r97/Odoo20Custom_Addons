# -*- coding: utf-8 -*-
##############################################################################
#
#    Cheque Guide & FAQ Module (راهنمای جامع مدیریت چک و اسناد تجاری)
#    Optimized for Odoo 20
#
##############################################################################

from odoo import models, fields, api, _


class ChequeGuide(models.TransientModel):
    _name = "cheque.guide"
    _description = "راهنمای جامع و تعاملی مدیریت چک و اسناد تجاری"

    name = fields.Char(string='عنوان', default='راهنمای جامع مدیریت چک و اسناد تجاری در اودو ۲۰')

    incoming_count = fields.Integer(string='کل چک‌های دریافتی', compute='_compute_stats')
    outgoing_count = fields.Integer(string='کل چک‌های پرداختی', compute='_compute_stats')
    overdue_count = fields.Integer(string='چک‌های سررسید گذشته', compute='_compute_stats')
    deposit_count = fields.Integer(string='چک‌های در جریان وصول نزد بانک', compute='_compute_stats')
    done_count = fields.Integer(string='چک‌های وصول شده', compute='_compute_stats')

    @api.depends_context('company')
    def _compute_stats(self):
        Cheque = self.env['cheque.manage'].sudo()
        company_id = self.env.company.id
        today = fields.Date.today()
        for rec in self:
            rec.incoming_count = Cheque.search_count([('company_id', '=', company_id), ('cheq_type', '=', 'incoming')])
            rec.outgoing_count = Cheque.search_count([('company_id', '=', company_id), ('cheq_type', '=', 'outgoing')])
            rec.overdue_count = Cheque.search_count([
                ('company_id', '=', company_id),
                ('state', 'in', ('register', 'deposit')),
                ('cheque_date', '<', today)
            ])
            rec.deposit_count = Cheque.search_count([
                ('company_id', '=', company_id),
                ('cheq_type', '=', 'incoming'),
                ('state', '=', 'deposit')
            ])
            rec.done_count = Cheque.search_count([
                ('company_id', '=', company_id),
                ('state', '=', 'done')
            ])

    @api.model
    def action_open_guide(self):
        """ایجاد رکورد موقت و باز کردن داشبورد راهنما در حالت خواندنی"""
        guide = self.create({})
        return {
            'name': _('راهنمای جامع و سوالات متداول چک'),
            'type': 'ir.actions.act_window',
            'res_model': 'cheque.guide',
            'view_mode': 'form',
            'res_id': guide.id,
            'target': 'current',
        }

    def action_open_incoming_cheques(self):
        action = self.env.ref('gt_cheque_management_odoo20.action_cheque_manage', raise_if_not_found=False)
        return action.sudo().read()[0] if action else False

    def action_open_outgoing_cheques(self):
        action = self.env.ref('gt_cheque_management_odoo20.action_cheque_manage_outgoing', raise_if_not_found=False)
        return action.sudo().read()[0] if action else False

    def action_open_overdue_cheques(self):
        action = self.env.ref('gt_cheque_management_odoo20.action_cheque_manage', raise_if_not_found=False)
        if action:
            res = action.sudo().read()[0]
            res['domain'] = [
                ('company_id', '=', self.env.company.id),
                ('state', 'in', ('register', 'deposit')),
                ('cheque_date', '<', fields.Date.to_string(fields.Date.today())),
            ]
            res['context'] = {'search_default_filter_overdue': 1}
            return res
        return False

    def action_open_reports(self):
        action = self.env.ref('gt_cheque_management_odoo20.action_cheque_report_wizard', raise_if_not_found=False)
        return action.sudo().read()[0] if action else False
