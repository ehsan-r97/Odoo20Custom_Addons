# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import fields, models


class MoadianJsonPreviewWizard(models.TransientModel):
    _name = 'moadian.json.preview.wizard'
    _description = 'پیش‌نمایش بسته JSON سامانه مودیان'

    move_id = fields.Many2one('account.move', string='فاکتور', readonly=True)
    taxid = fields.Char(string='شماره منحصر به فرد مالیاتی (۲۲ کاراکتر)', readonly=True)
    json_content = fields.Text(string='محتوای JSON صورتحساب الکترونیکی', readonly=True)

    def action_send_now(self):
        self.ensure_one()
        if self.move_id:
            self.move_id.action_moadian_send()
        return {'type': 'ir.actions.act_window_close'}
