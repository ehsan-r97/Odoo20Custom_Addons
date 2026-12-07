# -*- coding: utf-8 -*-
import json
from odoo import fields, models
from .persian_invoice_profile import TEMPLATE_SELECTION


class SaleOrder(models.Model):
    _name = 'sale.order'
    _inherit = ['sale.order', 'persian.report.mixin']

    subtotal_amount_per_line = fields.Monetary(compute='sale_order_compute')
    subtotal_discount = fields.Monetary(compute='sale_order_compute')
    total_discount = fields.Monetary(compute='sale_order_compute')
    amount_discounted = fields.Monetary(compute='sale_order_compute')
    total_taxes = fields.Monetary(compute='sale_order_compute')
    subtotal_amount_plus_tax_per_line = fields.Monetary(compute='sale_order_compute')
    show_report_note = fields.Boolean(
        string='چاپ توضیحات در پیش‌فاکتور',
        default=True,
        help='در صورت فعال بودن، توضیحات و شرایط پیش‌فاکتور در خروجی چاپی قرار می‌گیرد.',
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

    def action_confirm(self):
        res = super().action_confirm()
        for order in self:
            if not order.persian_print_snapshot:
                cfg = order.with_context(persian_ignore_snapshot=True)._resolve_persian_print_config(doc_kind='quotation')
                order.persian_print_snapshot = json.dumps(cfg, ensure_ascii=False)
        return res

    def action_refresh_print_snapshot(self):
        for order in self:
            cfg = order.with_context(persian_ignore_snapshot=True)._resolve_persian_print_config(doc_kind='quotation')
            order.persian_print_snapshot = json.dumps(cfg, ensure_ascii=False)
        return True

    def action_open_alt_print_wizard(self):
        self.ensure_one()
        wiz = self.env['persian.invoice.print.wizard'].create({
            'res_model': 'sale.order',
            'res_id': self.id,
            'template': self.persian_template or self._resolve_persian_print_config(doc_kind='quotation').get('template', 'classic'),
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
        self.note = company.get_quotation_default_note() or ''
        self.show_report_note = True

    def action_clear_note(self):
        self.ensure_one()
        self.note = False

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

    def get_report_note(self):
        self.ensure_one()
        if not self.show_report_note:
            return False
        if self.note:
            if '/terms' in str(self.note) and 'Terms & Conditions:' in str(self.note):
                company = self.company_id or self.env.company
                return company.get_quotation_default_note() or False
            return self.note
        return False

    def _compute_note(self):
        super()._compute_note()
        for order in self:
            company = order.company_id or self.env.company
            default_note = company.get_quotation_default_note()
            if default_note and (not order.note or ('/terms' in str(order.note) and 'Terms & Conditions:' in str(order.note))):
                order.note = default_note

    def get_date_order_jalali(self):
        self.ensure_one()
        return self._format_jalali_date(self.date_order)

    def get_buyer_info(self):
        self.ensure_one()
        partner = self.partner_invoice_id or self.partner_id
        return self._extract_partner_info(partner)

    def get_seller_info(self):
        self.ensure_one()
        return self._extract_seller_info(self.company_id or self.env.company)

    def _prepare_persian_report_data(self, force_template=None, force_informal=None):
        """Single-pass data preparation for fast QWeb quotation/sale order rendering."""
        self.ensure_one()
        cfg = self._resolve_persian_print_config(
            doc_kind='quotation',
            force_template=force_template,
            force_informal=force_informal,
        )
        company = self.company_id or self.env.company
        seller = self._extract_seller_info(company)
        buyer = self._extract_partner_info(self.partner_invoice_id or self.partner_id)

        if self.state in ('draft', 'sent'):
            doc_title = cfg['label_document_quotation']
        else:
            doc_title = cfg['label_document_order']

        date_str = self._format_jalali_date(self.date_order) if cfg.get('use_jalali_date') else (str(self.date_order.date() if self.date_order else ''))
        due_date_str = self._format_jalali_date(self.validity_date) if cfg.get('use_jalali_date') else (str(self.validity_date or ''))

        discount_prod = getattr(company, 'sale_discount_product_id', False)
        discount_prod_id = discount_prod.id if discount_prod else False

        lines = []
        idx = 0
        for line in self._get_order_lines_to_report():
            if line.display_type:
                continue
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
                'qty': int(line.product_uom_qty) if line.product_uom_qty == int(line.product_uom_qty) else line.product_uom_qty,
                'price_unit': int(line.price_unit),
                'gross': int(line.amount_per_line),
                'discount': int(line.discount_per_line),
                'after_discount': int(line.price_subtotal),
                'tax': int(line.price_tax),
                'total': int(line.amount_plus_tax_per_line),
            })

        narration = self.get_report_note() if cfg.get('show_notes') else False
        qr_uri = False
        if cfg.get('show_qr_code'):
            qr_payload = f"Quotation:{self.name}|Date:{date_str}|Seller:{seller['name']}|Buyer:{buyer['name']}|Total:{int(self.amount_total)}"
            qr_uri = self._build_qr_data_uri(qr_payload)

        return {
            'cfg': cfg,
            'dir': self._text_dir,
            'doc_kind': 'quotation',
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
            'amount_residual': int(self.amount_total),
            'payments': [],
            'payment_total': 0,
            'narration': narration,
            'qr_uri': qr_uri,
        }

    def sale_order_compute(self):
        for record in self:
            subtotal_amount_per_line = 0
            subtotal_discount = 0
            total_discount = 0
            amount_discounted = 0
            total_taxes = 0
            subtotal_amount_plus_tax_per_line = 0

            discount_prod = getattr(record.company_id, 'sale_discount_product_id', False)
            discount_prod_id = discount_prod.id if discount_prod else False

            for line in record.order_line:
                subtotal_discount += (line.discount / 100) * line.price_unit * line.product_uom_qty
                if discount_prod_id and discount_prod_id == line.product_id.id:
                    total_discount += line.amount_plus_tax_per_line
                else:
                    subtotal_amount_per_line += line.amount_per_line
                    amount_discounted += line.price_subtotal
                    total_taxes += line.price_tax
                    subtotal_amount_plus_tax_per_line += line.amount_plus_tax_per_line

            record.subtotal_amount_per_line = subtotal_amount_per_line
            record.subtotal_discount = subtotal_discount
            record.total_discount = abs(total_discount)
            record.amount_discounted = amount_discounted
            record.total_taxes = total_taxes
            record.subtotal_amount_plus_tax_per_line = subtotal_amount_plus_tax_per_line
