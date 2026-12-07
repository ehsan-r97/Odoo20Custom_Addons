# -*- coding: utf-8 -*-
import json
from odoo import fields, models
from .persian_invoice_profile import TEMPLATE_SELECTION


class AccountMove(models.Model):
    _name = 'account.move'
    _inherit = ['account.move', 'persian.report.mixin']

    subtotal_amount_per_line = fields.Monetary(compute='account_move_compute')
    subtotal_discount = fields.Monetary(compute='account_move_compute')
    total_discount = fields.Monetary(compute='account_move_compute')
    amount_discounted = fields.Monetary(compute='account_move_compute')
    amount_undiscounted = fields.Monetary(compute='account_move_compute')
    total_taxes = fields.Monetary(compute='account_move_compute')
    subtotal_amount_plus_tax_per_line = fields.Monetary(compute='account_move_compute')
    show_report_note = fields.Boolean(
        string='چاپ توضیحات در فاکتور',
        default=True,
        help='در صورت فعال بودن، توضیحات و شرایط فاکتور در خروجی چاپی قرار می‌گیرد.',
    )
    persian_profile_id = fields.Many2one(
        'persian.invoice.profile',
        string='پروفایل چاپ فارسی',
        help='در صورت انتخاب، تنظیمات چاپ این سند از این پروفایل خوانده می‌شود.',
    )
    persian_template = fields.Selection(
        TEMPLATE_SELECTION,
        string='قالب چاپی اختصاصی',
        help='در صورت انتخاب، این قالب بر قالب پروفایل اولویت دارد.',
    )
    persian_print_snapshot = fields.Text(
        string='اسنپ‌شات تنظیمات چاپ',
        copy=False,
    )

    def action_post(self):
        res = super().action_post()
        for move in self.filtered(lambda m: m.move_type in ('out_invoice', 'out_refund')):
            if not move.persian_print_snapshot:
                cfg = move.with_context(persian_ignore_snapshot=True)._resolve_persian_print_config(doc_kind='invoice')
                move.persian_print_snapshot = json.dumps(cfg, ensure_ascii=False)
        return res

    def action_refresh_print_snapshot(self):
        for move in self:
            cfg = move.with_context(persian_ignore_snapshot=True)._resolve_persian_print_config(doc_kind='invoice')
            move.persian_print_snapshot = json.dumps(cfg, ensure_ascii=False)
        return True

    def action_open_alt_print_wizard(self):
        self.ensure_one()
        wiz = self.env['persian.invoice.print.wizard'].create({
            'res_model': 'account.move',
            'res_id': self.id,
            'template': self.persian_template or self._resolve_persian_print_config(doc_kind='invoice').get('template', 'classic'),
        })
        return {
            'name': 'چاپ با قالب جایگزین',
            'type': 'ir.actions.act_window',
            'res_model': 'persian.invoice.print.wizard',
            'res_id': wiz.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_load_default_note(self):
        self.ensure_one()
        company = self.company_id or self.env.company
        self.narration = company.get_invoice_default_note() or ''
        self.show_report_note = True

    def action_clear_note(self):
        self.ensure_one()
        self.narration = False

    def action_open_terms_settings(self):
        self.ensure_one()
        company = self.company_id or self.env.company
        view_id = self.env.ref('Persian_Invoice.view_persian_terms_company_form').id
        return {
            'name': 'تنظیمات متن و شرایط پیش‌فاکتور و فاکتور',
            'type': 'ir.actions.act_window',
            'res_model': 'res.company',
            'res_id': company.id,
            'view_mode': 'form',
            'views': [(view_id, 'form')],
            'target': 'new',
        }

    def get_report_narration(self):
        self.ensure_one()
        if not self.show_report_note:
            return False
        if self.narration:
            if '/terms' in str(self.narration) and 'Terms & Conditions:' in str(self.narration):
                company = self.company_id or self.env.company
                return company.get_invoice_default_note() or False
            return self.narration
        return False

    def _compute_narration(self):
        super()._compute_narration()
        for move in self.filtered(lambda m: m.is_sale_document(include_receipts=True)):
            company = move.company_id or self.env.company
            default_note = company.get_invoice_default_note()
            if default_note and (not move.narration or ('/terms' in str(move.narration) and 'Terms & Conditions:' in str(move.narration))):
                move.narration = default_note

    def get_invoice_date_jalali(self):
        self.ensure_one()
        return self._format_jalali_date(self.invoice_date)

    def get_payment_date_jalali(self, payment_date):
        self.ensure_one()
        return self._format_jalali_date(payment_date)

    def get_buyer_info(self):
        self.ensure_one()
        return self._extract_partner_info(self.partner_id)

    def get_seller_info(self):
        self.ensure_one()
        return self._extract_seller_info(self.company_id or self.env.company)

    def _prepare_persian_report_data(self, force_template=None, force_informal=None, print_with_payments=False):
        """Single-pass data preparation for fast QWeb invoice/refund rendering."""
        self.ensure_one()
        cfg = self._resolve_persian_print_config(
            doc_kind='invoice',
            force_template=force_template,
            force_informal=force_informal,
        )
        company = self.company_id or self.env.company
        seller = self._extract_seller_info(company)
        buyer = self._extract_partner_info(self.partner_id)

        if self.move_type == 'out_refund':
            doc_title = cfg['label_document_refund']
        elif self.move_type == 'out_invoice':
            doc_title = cfg['label_document_invoice']
        else:
            doc_title = 'سند حسابداری فروش'

        date_str = self._format_jalali_date(self.invoice_date) if cfg.get('use_jalali_date') else (str(self.invoice_date or ''))
        due_date_str = self._format_jalali_date(self.invoice_date_due) if cfg.get('use_jalali_date') else (str(self.invoice_date_due or ''))

        discount_prod = getattr(company, 'sale_discount_product_id', False)
        discount_prod_id = discount_prod.id if discount_prod else False

        lines = []
        idx = 0
        for line in self.invoice_line_ids.filtered(lambda l: l.display_type == 'product'):
            if discount_prod_id and line.product_id.id == discount_prod_id:
                continue
            idx += 1
            title = line.product_id.display_name if line.product_id else line.name
            desc = ''
            if cfg.get('col_description') and line.product_id and line.name and line.name.strip() != (title or '').strip():
                desc = line.name
            lines.append({
                'index': idx,
                'code': line.product_id.default_code or '' if line.product_id else '',
                'title': title or '',
                'desc': desc,
                'unit': line.product_uom_id.name if line.product_uom_id else '',
                'qty': int(line.quantity) if line.quantity == int(line.quantity) else line.quantity,
                'price_unit': int(line.price_unit),
                'gross': int(line.amount_per_line),
                'discount': int(line.discount_per_line),
                'after_discount': int(line.price_subtotal),
                'tax': int(line.price_tax),
                'total': int(line.price_total),
            })

        payments = []
        payment_total = 0
        if print_with_payments and cfg.get('show_payments'):
            pw = self.sudo().invoice_payments_widget
            raw_payments = pw.get('content', []) if isinstance(pw, dict) else []
            p_idx = 0
            for p in raw_payments:
                if not p.get('is_exchange'):
                    p_idx += 1
                    amt = int(p.get('amount') or 0)
                    payment_total += amt
                    payments.append({
                        'index': p_idx,
                        'date': self._format_jalali_date(p.get('date')) if cfg.get('use_jalali_date') else str(p.get('date') or ''),
                        'amount': amt,
                    })

        narration = self.get_report_narration() if cfg.get('show_notes') else False
        qr_uri = False
        if cfg.get('show_qr_code'):
            qr_payload = f"Invoice:{self.name}|Date:{date_str}|Seller:{seller['name']}|Buyer:{buyer['name']}|Total:{int(self.amount_total)}"
            qr_uri = self._build_qr_data_uri(qr_payload)

        return {
            'cfg': cfg,
            'dir': self._text_dir,
            'doc_kind': 'invoice',
            'doc_title': doc_title,
            'doc_number': self.name or '',
            'date_str': date_str,
            'due_date_str': due_date_str,
            'currency_label': self._get_currency_label(self.currency_id),
            'company': company,
            'seller': seller,
            'buyer': buyer,
            'lines': lines,
            'col_count': self._get_col_count(cfg),
            'subtotal_gross': int(self.subtotal_amount_per_line),
            'subtotal_discount': int(self.subtotal_discount),
            'amount_discounted': int(self.amount_discounted),
            'total_taxes': int(self.total_taxes),
            'total_discount': int(self.total_discount),
            'amount_total': int(self.amount_total),
            'amount_residual': int(self.amount_residual),
            'payments': payments,
            'payment_total': payment_total,
            'narration': narration,
            'qr_uri': qr_uri,
        }

    def account_move_compute(self):
        for record in self:
            subtotal_amount_per_line = 0
            subtotal_discount = 0
            total_discount = 0
            amount_discounted = 0
            amount_undiscounted = 0
            total_taxes = 0

            discount_prod = getattr(record.company_id, 'sale_discount_product_id', False)
            discount_prod_id = discount_prod.id if discount_prod else False

            for invoice_line_id in record.invoice_line_ids:
                subtotal_discount += (invoice_line_id.discount / 100) * invoice_line_id.price_unit * invoice_line_id.quantity
                amount_undiscounted += (
                    (invoice_line_id.price_subtotal * 100) / (100 - invoice_line_id.discount)
                    if invoice_line_id.discount != 100
                    else (invoice_line_id.price_unit * invoice_line_id.quantity)
                )
                if discount_prod_id and discount_prod_id == invoice_line_id.product_id.id:
                    total_discount += invoice_line_id.price_total
                else:
                    subtotal_amount_per_line += invoice_line_id.amount_per_line
                    amount_discounted += invoice_line_id.price_subtotal
                    total_taxes += invoice_line_id.price_tax

            record.subtotal_amount_per_line = subtotal_amount_per_line
            record.subtotal_discount = subtotal_discount
            record.total_discount = abs(total_discount)
            record.amount_discounted = amount_discounted
            record.amount_undiscounted = amount_undiscounted
            record.total_taxes = total_taxes
            record.subtotal_amount_plus_tax_per_line = amount_discounted + total_taxes
