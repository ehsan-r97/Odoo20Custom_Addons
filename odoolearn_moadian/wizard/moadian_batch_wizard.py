# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MoadianBatchWizard(models.TransientModel):
    _name = 'moadian.batch.wizard'
    _description = 'ویزارد ارسال و استعلام گروهی سامانه مودیان'

    operation = fields.Selection([
        ('send', 'ارسال گروهی صورتحساب‌های تاییدشده'),
        ('inquiry', 'استعلام گروهی وضعیت فاکتورهای ارسال‌شده'),
    ], string='نوع عملیات', default='send', required=True)

    move_ids = fields.Many2many(
        'account.move',
        string='فاکتورهای انتخاب‌شده',
    )
    move_count = fields.Integer(
        string='تعداد فاکتورها',
        compute='_compute_move_count',
    )

    @api.depends('move_ids')
    def _compute_move_count(self):
        for rec in self:
            rec.move_count = len(rec.move_ids)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_ids = self.env.context.get('active_ids') or []
        if active_ids:
            moves = self.env['account.move'].browse(active_ids).filtered(
                lambda m: m.move_type in ('out_invoice', 'out_refund') and m.state == 'posted'
            )
            res['move_ids'] = [(6, 0, moves.ids)]
        return res

    def action_execute(self):
        self.ensure_one()
        if not self.move_ids:
            raise UserError(_("هیچ فاکتور فروش تایید شده‌ای برای پردازش انتخاب نشده است."))

        success_count = 0
        fail_count = 0
        errors = []

        for move in self.move_ids:
            try:
                if self.operation == 'send':
                    if move.moadian_status not in ('success', 'cancelled'):
                        move.action_moadian_send()
                        if move.moadian_status in ('sent', 'success'):
                            success_count += 1
                        else:
                            fail_count += 1
                            errors.append(f"{move.name}: {move.moadian_last_error or 'خطا'}")
                else:
                    if move.moadian_reference_number:
                        move.action_moadian_inquiry()
                        if move.moadian_status == 'success':
                            success_count += 1
                        elif move.moadian_status == 'failed':
                            fail_count += 1
                            errors.append(f"{move.name}: {move.moadian_last_error or 'خطا'}")
            except Exception as exc:
                fail_count += 1
                errors.append(f"{move.name}: {str(exc)}")

        msg = _("پردازش گروهی انجام شد.\nموفق: %s | ناموفق: %s") % (success_count, fail_count)
        if errors:
            msg += "\n\n" + "\n".join(errors[:5])

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('نتیجه عملیات گروهی سامانه مودیان'),
                'message': msg,
                'type': 'warning' if fail_count else 'success',
                'sticky': bool(fail_count),
            },
        }
