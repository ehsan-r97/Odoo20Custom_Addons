# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

import datetime
import json
import logging

from odoo import api, fields, models, _
from odoo.exceptions import UserError

from . import moadian_api, moadian_crypto

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    moadian_status = fields.Selection([
        ('none', 'ارسال نشده'),
        ('pending', 'آماده ارسال'),
        ('sent', 'ارسال‌شده (در انتظار تایید)'),
        ('success', 'تایید شده (سامانه مودیان)'),
        ('failed', 'دارای خطا / رد شده'),
        ('cancelled', 'ابطال شده'),
    ], string='وضعیت سامانه مودیان', default='none', copy=False, tracking=True, index=True)

    moadian_inty = fields.Selection([
        ('1', 'نوع اول (فروش به مودیان - B2B)'),
        ('2', 'نوع دوم (مصرف‌کننده نهایی - B2C)'),
        ('3', 'نوع سوم (دستگاه کارتخوان)'),
    ], string='نوع صورتحساب', default=lambda self: self.env.company.moadian_default_inty or '1', copy=False)

    moadian_inp = fields.Selection([
        ('1', 'الگوی ۱: فروش کالا و خدمات'),
        ('2', 'الگوی ۲: فروش ارزی'),
        ('3', 'الگوی ۳: طلا، جواهر و پلاتین'),
        ('4', 'الگوی ۴: قرارداد پیمانکاری'),
        ('5', 'الگوی ۵: قبوض خدماتی'),
        ('6', 'الگوی ۶: بلیط هواپیما'),
        ('7', 'الگوی ۷: صادرات'),
    ], string='الگوی صورتحساب', default=lambda self: self.env.company.moadian_default_inp or '1', copy=False)

    moadian_ins = fields.Selection([
        ('1', '۱ - اصلی'),
        ('2', '۲ - اصلاحی'),
        ('3', '۳ - ابطالی'),
        ('4', '۴ - برگشت از فروش'),
    ], string='موضوع صورتحساب', default='1', copy=False)

    moadian_setm = fields.Selection([
        ('1', '۱ - نقدی'),
        ('2', '۲ - نسیه'),
        ('3', '۳ - نقدی / نسیه'),
    ], string='روش تسویه', default='1', copy=False)

    moadian_cap = fields.Monetary(
        string='مبلغ پرداخت نقدی (ریال)',
        currency_field='company_currency_id',
        copy=False,
    )
    moadian_insp = fields.Monetary(
        string='مبلغ نسیه (ریال)',
        currency_field='company_currency_id',
        compute='_compute_moadian_insp',
        store=True,
    )

    moadian_taxid = fields.Char(
        string='شماره منحصر به فرد مالیاتی (۲۲ کاراکتر)',
        size=22,
        copy=False,
        readonly=True,
        index=True,
    )
    moadian_irtaxid = fields.Char(
        string='شماره مالیاتی صورتحساب مرجع',
        size=22,
        copy=False,
        help='در صورتحساب‌های اصلاحی، ابطالی و برگشت از فروش، شماره مالیاتی ۲۲ کاراکتری فاکتور اصلی را وارد کنید.',
    )
    moadian_reference_invoice_id = fields.Many2one(
        'account.move',
        string='فاکتور مرجع سامانه مودیان',
        domain="[('move_type', '=', 'out_invoice'), ('moadian_taxid', '!=', False)]",
        copy=False,
    )
    moadian_inno = fields.Integer(
        string='سریال داخلی صورتحساب (inno)',
        copy=False,
        readonly=True,
    )
    moadian_uid = fields.Char(
        string='شناسه ارسال (UID)',
        copy=False,
        readonly=True,
    )
    moadian_reference_number = fields.Char(
        string='شماره پیگیری سامانه (Reference)',
        copy=False,
        readonly=True,
        index=True,
    )
    moadian_send_date = fields.Datetime(
        string='تاریخ آخرین ارسال',
        copy=False,
        readonly=True,
    )
    moadian_last_error = fields.Text(
        string='آخرین پیام / خطای سامانه مودیان',
        copy=False,
        readonly=True,
    )
    moadian_log_ids = fields.One2many(
        'moadian.log',
        'move_id',
        string='تاریخچه ارسال و استعلام',
    )

    @api.depends('amount_total_signed', 'moadian_setm', 'moadian_cap')
    def _compute_moadian_insp(self):
        for move in self:
            total = abs(move.amount_total_signed or 0.0)
            if move.moadian_setm == '1':
                move.moadian_insp = 0.0
            elif move.moadian_setm == '2':
                move.moadian_insp = total
            else:
                move.moadian_insp = max(0.0, total - (move.moadian_cap or 0.0))

    @api.onchange('moadian_reference_invoice_id')
    def _onchange_moadian_reference_invoice_id(self):
        if self.moadian_reference_invoice_id and self.moadian_reference_invoice_id.moadian_taxid:
            self.moadian_irtaxid = self.moadian_reference_invoice_id.moadian_taxid

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        for move in moves:
            if move.move_type == 'out_refund' and move.moadian_ins == '1':
                move.moadian_ins = '4'
            if move.reversed_entry_id and move.reversed_entry_id.moadian_taxid and not move.moadian_irtaxid:
                move.moadian_reference_invoice_id = move.reversed_entry_id.id
                move.moadian_irtaxid = move.reversed_entry_id.moadian_taxid
        return moves

    def _moadian_validate_before_send(self):
        self.ensure_one()
        company = self.company_id
        if not company.moadian_enabled:
            raise UserError(_("سامانه مودیان برای شرکت «%s» فعال نشده است. لطفاً از بخش تنظیمات اقدام کنید.") % company.name)
        if self.state != 'posted':
            raise UserError(_("فقط فاکتورهای تایید شده (Posted) قابل ارسال به سامانه مودیان هستند."))
        if self.move_type not in ('out_invoice', 'out_refund'):
            raise UserError(_("فقط فاکتورهای فروش و برگشت از فروش قابل ارسال به سامانه مودیان هستند."))
        if self.moadian_status in ('success', 'cancelled'):
            raise UserError(_("این فاکتور قبلاً در سامانه مودیان تایید نهایی یا ابطال شده است."))

        fid = (company.moadian_fiscal_id or '').strip()
        if len(fid) != 6 or not fid.isalnum():
            raise UserError(_("شناسه یکتای حافظه مالیاتی شرکت باید دقیقاً ۶ کاراکتر باشد."))

        seller_econ = (company.moadian_economic_code or company.moadian_national_id or company.vat or '').strip()
        if not seller_econ:
            raise UserError(_("کد اقتصادی یا شناسه ملی شرکت در تنظیمات سامانه مودیان وارد نشده است."))

        if self.moadian_ins in ('2', '3', '4'):
            if not self.moadian_irtaxid or len(self.moadian_irtaxid.strip()) != 22:
                raise UserError(_("برای صورتحساب اصلاحی، ابطالی یا برگشت از فروش، وارد کردن شماره مالیاتی مرجع ۲۲ کاراکتری الزامی است."))

        if self.moadian_inty == '1':
            partner = self.partner_id
            buyer_id = (partner.moadian_national_id or partner.moadian_economic_code or partner.vat or '').strip()
            if not buyer_id:
                raise UserError(_("در صورتحساب نوع اول، خریدار (%s) باید دارای کد/شناسه ملی یا کد اقتصادی باشد.") % partner.name)

        product_lines = self.invoice_line_ids.filtered(lambda l: l.display_type == 'product' or not l.display_type)
        if not product_lines:
            raise UserError(_("فاکتور فاقد سطر کالا یا خدمات است."))

        for line in product_lines:
            if not line.product_id:
                raise UserError(_("سطر «%s» فاقد محصول است. هر سطر باید به یک محصول با شناسه ۱۳ رقمی متصل باشد.") % line.name)
            sstid = (line.product_id.moadian_sstid or '').strip()
            if not sstid or len(sstid) != 13 or not sstid.isdigit():
                raise UserError(_(
                    "محصول «%s» فاقد شناسه کالا/خدمت ۱۳ رقمی معتبر (SSTID) در تب سامانه مودیان است."
                ) % line.product_id.display_name)

    def _moadian_ensure_taxid(self, force_new_serial=False):
        """Allocate internal serial (inno) and compute 22-char Verhoeff Tax ID."""
        self.ensure_one()
        if not self.moadian_inno or force_new_serial:
            self.moadian_inno = self.company_id._get_next_moadian_serial()
        inv_date = self.invoice_date or fields.Date.context_today(self)
        if not self.moadian_taxid or force_new_serial:
            self.moadian_taxid = moadian_crypto.generate_tax_id(
                self.company_id.moadian_fiscal_id,
                inv_date,
                self.moadian_inno,
            )
        return self.moadian_taxid

    def _moadian_build_payload(self, force_ins=None, force_irtaxid=None):
        """Build the exact INTA Moadian API v2 invoice JSON dictionary."""
        self.ensure_one()
        company = self.company_id
        partner = self.partner_id
        ins_val = int(force_ins or self.moadian_ins or '1')
        irtaxid_val = force_irtaxid or (self.moadian_irtaxid.strip() if self.moadian_irtaxid else None)

        inv_date = self.invoice_date or fields.Date.context_today(self)
        inv_dt = datetime.datetime.combine(inv_date, datetime.time(12, 0, 0), tzinfo=datetime.timezone.utc)
        now_dt = datetime.datetime.now(datetime.timezone.utc)
        indatim_ms = int(inv_dt.timestamp() * 1000)
        indati2m_ms = int(now_dt.timestamp() * 1000)

        seller_econ = (company.moadian_economic_code or company.moadian_national_id or company.vat or '').strip()

        body = []
        tprdis = 0
        tdis = 0
        tadis = 0
        tvam = 0
        todam = 0

        if ins_val != 3:
            product_lines = self.invoice_line_ids.filtered(lambda l: l.display_type == 'product' or not l.display_type)
            for line in product_lines:
                prod = line.product_id
                am = abs(float(line.quantity or 0.0))
                fee = abs(float(line.price_unit or 0.0))
                prdis = int(round(am * fee))
                dis = int(round(prdis * (float(line.discount or 0.0) / 100.0)))
                adis = prdis - dis

                # Compute VAT rate from line taxes
                vra = 0.0
                for tax in line.tax_ids:
                    if tax.amount_type == 'percent' and tax.amount > 0:
                        vra += float(tax.amount)
                vam = int(round(adis * vra / 100.0))

                olr = float(prod.moadian_olr or 0.0)
                odam = int(round(adis * olr / 100.0)) if olr > 0 else 0
                tsstam = adis + vam + odam

                tprdis += prdis
                tdis += dis
                tadis += adis
                tvam += vam
                todam += odam

                line_dict = {
                    'sstid': (prod.moadian_sstid or '').strip(),
                    'sstt': (prod.moadian_sstt or line.name or prod.name or '')[:400],
                    'am': am,
                    'mu': prod.moadian_mu or '164',
                    'fee': fee,
                    'prdis': prdis,
                    'dis': dis,
                    'adis': adis,
                    'vra': vra,
                    'vam': vam,
                    'tsstam': tsstam,
                }
                if prod.moadian_olt and olr > 0:
                    line_dict['olt'] = prod.moadian_olt
                    line_dict['olr'] = olr
                    line_dict['odam'] = odam
                body.append(line_dict)

        tbill = tadis + tvam + todam
        setm = int(self.moadian_setm or '1')
        if setm == 1:
            cap = tbill
            insp = 0
        elif setm == 2:
            cap = 0
            insp = tbill
        else:
            cap = min(tbill, int(round(self.moadian_cap or 0.0)))
            insp = max(0, tbill - cap)

        header = {
            'taxid': self.moadian_taxid,
            'indatim': indatim_ms,
            'indati2m': indati2m_ms,
            'inty': int(self.moadian_inty or '1'),
            'inno': format(self.moadian_inno or 1, '010X'),
            'inp': int(self.moadian_inp or '1'),
            'ins': ins_val,
            'tins': seller_econ,
            'sbc': (company.moadian_branch_code or '0000').strip(),
            'tprdis': tprdis,
            'tdis': tdis,
            'tadis': tadis,
            'tvam': tvam,
            'todam': todam,
            'tbill': tbill,
            'setm': setm,
            'cap': cap,
            'insp': insp,
        }
        if ins_val in (2, 3, 4) and irtaxid_val:
            header['irtaxid'] = irtaxid_val

        if int(self.moadian_inty or '1') == 1:
            header['tob'] = int(partner.moadian_person_type or ('2' if partner.is_company else '1'))
            buyer_bid = (partner.moadian_national_id or '').strip()
            buyer_tinb = (partner.moadian_economic_code or partner.vat or buyer_bid).strip()
            buyer_bpc = (partner.moadian_postal_code or partner.zip or '').strip()
            if buyer_bid:
                header['bid'] = buyer_bid
            if buyer_tinb:
                header['tinb'] = buyer_tinb
            if partner.moadian_branch_code:
                header['bbc'] = partner.moadian_branch_code.strip()
            if buyer_bpc:
                header['bpc'] = buyer_bpc
            if partner.moadian_passport_no:
                header['bpn'] = partner.moadian_passport_no.strip()

        return {
            'header': header,
            'body': body,
            'payments': [],
        }

    def action_moadian_send(self):
        """Send this invoice to the Iranian Moadian Tax System."""
        for move in self:
            move._moadian_validate_before_send()
            # Generate a fresh serial if previous attempt failed or no taxid yet
            force_new = (move.moadian_status == 'failed' and bool(move.moadian_taxid))
            move._moadian_ensure_taxid(force_new_serial=force_new)
            payload = move._moadian_build_payload()

            client = moadian_api.MoadianApiClient(move.company_id)
            res = client.send_invoice(payload)

            log_status = res['status'] if res['status'] in ('sent', 'success', 'failed') else 'failed'
            self.env['moadian.log'].create({
                'company_id': move.company_id.id,
                'move_id': move.id,
                'action_type': 'send',
                'status': log_status,
                'taxid': move.moadian_taxid,
                'uid': res.get('uid'),
                'reference_number': res.get('reference_number'),
                'request_payload': json.dumps(payload, indent=2, ensure_ascii=False),
                'response_payload': json.dumps(res.get('raw_response'), indent=2, ensure_ascii=False)
                if isinstance(res.get('raw_response'), (dict, list)) else str(res.get('raw_response') or ''),
                'error_message': res.get('error_message') or False,
            })

            move.write({
                'moadian_status': res['status'],
                'moadian_uid': res.get('uid') or move.moadian_uid,
                'moadian_reference_number': res.get('reference_number') or move.moadian_reference_number,
                'moadian_send_date': fields.Datetime.now(),
                'moadian_last_error': res.get('error_message') or False,
            })

            if res.get('success'):
                move.message_post(
                    body=_("صورتحساب به سامانه مودیان ارسال شد.<br/>شماره مالیاتی: <b>%s</b><br/>شماره پیگیری: <b>%s</b>") % (
                        move.moadian_taxid, res.get('reference_number') or '-'
                    )
                )
            else:
                move.message_post(
                    body=_("خطا در ارسال به سامانه مودیان:<br/><pre>%s</pre>") % (res.get('error_message') or 'خطای نامشخص')
                )
        return True

    def action_moadian_inquiry(self):
        """Inquiry invoice status from Moadian using reference_number."""
        for move in self:
            if not move.moadian_reference_number:
                raise UserError(_("فاکتور «%s» هنوز دارای شماره پیگیری سامانه مودیان نیست.") % move.name)

            client = moadian_api.MoadianApiClient(move.company_id)
            res = client.inquiry_by_reference(move.moadian_reference_number)

            log_status = res['status'] if res['status'] in ('sent', 'success', 'failed') else 'failed'
            self.env['moadian.log'].create({
                'company_id': move.company_id.id,
                'move_id': move.id,
                'action_type': 'inquiry',
                'status': log_status,
                'taxid': move.moadian_taxid,
                'uid': move.moadian_uid,
                'reference_number': move.moadian_reference_number,
                'response_payload': json.dumps(res.get('raw_response'), indent=2, ensure_ascii=False)
                if isinstance(res.get('raw_response'), (dict, list)) else str(res.get('raw_response') or ''),
                'error_message': res.get('error_message') or False,
            })

            move.write({
                'moadian_status': res['status'],
                'moadian_last_error': res.get('error_message') or False,
            })

            if res['status'] == 'success':
                move.message_post(
                    body=_("تاییدیه نهایی سامانه مودیان دریافت شد. شماره مالیاتی: <b>%s</b>") % move.moadian_taxid
                )
        return True

    def action_moadian_cancel(self):
        """Send an electronic cancellation invoice (ابطالی - ins=3) referencing this invoice."""
        for move in self:
            if not move.moadian_taxid or move.moadian_status != 'success':
                raise UserError(_("فقط صورتحساب‌های تایید شده (Success) در سامانه مودیان قابل ابطال هستند."))
            orig_taxid = move.moadian_taxid
            move._moadian_ensure_taxid(force_new_serial=True)
            payload = move._moadian_build_payload(force_ins='3', force_irtaxid=orig_taxid)

            client = moadian_api.MoadianApiClient(move.company_id)
            res = client.send_invoice(payload)

            log_status = res['status'] if res['status'] in ('sent', 'success', 'failed') else 'failed'
            self.env['moadian.log'].create({
                'company_id': move.company_id.id,
                'move_id': move.id,
                'action_type': 'cancel',
                'status': log_status,
                'taxid': move.moadian_taxid,
                'uid': res.get('uid'),
                'reference_number': res.get('reference_number'),
                'request_payload': json.dumps(payload, indent=2, ensure_ascii=False),
                'response_payload': json.dumps(res.get('raw_response'), indent=2, ensure_ascii=False)
                if isinstance(res.get('raw_response'), (dict, list)) else str(res.get('raw_response') or ''),
                'error_message': res.get('error_message') or False,
            })

            if res.get('success'):
                move.write({
                    'moadian_status': 'cancelled',
                    'moadian_ins': '3',
                    'moadian_irtaxid': orig_taxid,
                    'moadian_uid': res.get('uid'),
                    'moadian_reference_number': res.get('reference_number'),
                    'moadian_send_date': fields.Datetime.now(),
                    'moadian_last_error': False,
                })
                move.message_post(
                    body=_("صورتحساب ابطالی با موفقیت به سامانه مودیان ارسال شد.<br/>مرجع ابطال‌شده: <b>%s</b><br/>شماره مالیاتی ابطالی: <b>%s</b>") % (
                        orig_taxid, move.moadian_taxid
                    )
                )
            else:
                move.write({'moadian_last_error': res.get('error_message')})
        return True

    def action_moadian_preview_json(self):
        """Open a wizard to inspect the exact JSON payload before sending."""
        self.ensure_one()
        self._moadian_validate_before_send()
        if not self.moadian_taxid:
            self._moadian_ensure_taxid(force_new_serial=False)
        payload = self._moadian_build_payload()
        wizard = self.env['moadian.json.preview.wizard'].create({
            'move_id': self.id,
            'taxid': self.moadian_taxid,
            'json_content': json.dumps(payload, indent=2, ensure_ascii=False),
        })
        return {
            'name': _('پیش‌نمایش بسته JSON سامانه مودیان'),
            'type': 'ir.actions.act_window',
            'res_model': 'moadian.json.preview.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

    @api.model
    def _cron_moadian_auto_inquiry(self):
        """Periodic cron job to inquiry pending/sent Moadian invoices."""
        pending_moves = self.search([
            ('moadian_status', 'in', ('sent', 'pending')),
            ('moadian_reference_number', '!=', False),
            ('company_id.moadian_enabled', '=', True),
            ('company_id.moadian_auto_inquiry', '=', True),
        ], limit=50)
        for move in pending_moves:
            try:
                move.action_moadian_inquiry()
            except Exception as exc:
                _logger.warning("Moadian auto-inquiry failed for %s: %s", move.name, exc)
