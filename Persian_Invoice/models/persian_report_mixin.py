# -*- coding: utf-8 -*-
import base64
import io
import json
import jdatetime
from odoo import fields, models

try:
    import qrcode
except ImportError:
    qrcode = None


class PersianReportMixin(models.AbstractModel):
    _name = 'persian.report.mixin'
    _description = 'ابزار مشترک گزارش‌های فارسی اودو ۲۰'

    def _format_jalali_date(self, dt_val):
        if not dt_val:
            return ''
        if isinstance(dt_val, str):
            dt_val = fields.Date.from_string(dt_val)
        elif hasattr(dt_val, 'date'):
            dt_val = dt_val.date()
        return jdatetime.date.fromgregorian(date=dt_val).strftime('%Y/%m/%d')

    def _extract_partner_info(self, partner):
        if not partner:
            return {
                'name': '',
                'phone': '',
                'economic_code': '',
                'national_code': '',
                'registration_no': '',
                'postal_code': '',
                'street': '',
                'street2': '',
                'city': '',
            }

        name = partner.name or ''
        phone = getattr(partner, 'phone', False) or getattr(partner, 'mobile', False) or ''
        economic_code = (
            getattr(partner, 'economic_code', False)
            or getattr(partner, 'l10n_ir_economic_code', False)
            or getattr(partner, 'vat', False)
            or ''
        )
        registration_no = (
            getattr(partner, 'registration_no', False)
            or getattr(partner, 'l10n_ir_registration_number', False)
            or getattr(partner, 'company_registry', False)
            or ''
        )
        national_code = (
            getattr(partner, 'national_code', False)
            or getattr(partner, 'l10n_ir_legal_id', False)
            or getattr(partner, 'l10n_ir_national_code', False)
            or ''
        )
        if not national_code:
            if getattr(partner, 'l10n_ir_economic_code', False) and getattr(partner, 'vat', False):
                national_code = partner.vat

        postal_code = getattr(partner, 'l10n_ir_postal_code', False) or getattr(partner, 'zip', False) or ''
        return {
            'name': name,
            'phone': phone,
            'economic_code': economic_code or '',
            'national_code': national_code or '',
            'registration_no': registration_no or '',
            'postal_code': postal_code or '',
            'street': partner.street or '',
            'street2': partner.street2 or '',
            'city': partner.city or '',
        }

    def _extract_seller_info(self, company):
        partner = company.partner_id
        info = self._extract_partner_info(partner)
        if not info['name'] and company.name:
            info['name'] = company.name
        if not info['phone'] and company.phone:
            info['phone'] = company.phone
        if not info['economic_code']:
            info['economic_code'] = (
                getattr(company, 'economic_code', False)
                or getattr(company, 'l10n_ir_economic_code', False)
                or getattr(partner, 'l10n_ir_economic_code', False)
                or (company.vat and str(company.vat).strip())
                or (partner.vat and str(partner.vat).strip())
                or ''
            )
        if not info['registration_no']:
            info['registration_no'] = (
                getattr(company, 'registration_no', False)
                or getattr(company, 'l10n_ir_registration_number', False)
                or getattr(company, 'company_registry', False)
                or getattr(partner, 'company_registry', False)
                or ''
            )
        if not info['national_code']:
            info['national_code'] = (
                getattr(company, 'national_code', False)
                or getattr(company, 'l10n_ir_legal_id', False)
                or getattr(company, 'l10n_ir_national_code', False)
                or getattr(partner, 'l10n_ir_legal_id', False)
                or getattr(partner, 'l10n_ir_national_code', False)
                or (company.vat and len(str(company.vat).strip()) in (10, 11) and str(company.vat).strip())
                or (partner.vat and len(str(partner.vat).strip()) in (10, 11) and str(partner.vat).strip())
                or ''
            )
        if not info['postal_code']:
            info['postal_code'] = getattr(company, 'l10n_ir_postal_code', False) or getattr(company, 'zip', False) or ''
        if not info['street']:
            info['street'] = company.street or ''
        if not info['street2']:
            info['street2'] = company.street2 or ''
        if not info['city']:
            info['city'] = company.city or ''
        return info

    def _build_qr_data_uri(self, payload_str):
        if not qrcode or not payload_str:
            return False
        qr = qrcode.QRCode(version=1, box_size=4, border=1)
        qr.add_data(payload_str)
        qr.make(fit=True)
        img = qr.make_image(fill_color='black', back_color='white')
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        b64 = base64.b64encode(buf.getvalue()).decode('ascii')
        return f'data:image/png;base64,{b64}'

    def _resolve_persian_print_config(self, doc_kind='invoice', force_template=None, force_informal=None):
        """Resolve print configuration following the 4-tier priority:
        1. Document-level snapshot (when confirmed/posted) or document-level profile/template
        2. Partner-level profile
        3. Company-level default profile
        4. Module defaults
        """
        self.ensure_one()
        Profile = self.env['persian.invoice.profile'].sudo()

        # Tier 1a: Locked snapshot on confirmed/posted document
        snapshot_raw = getattr(self, 'persian_print_snapshot', False)
        if snapshot_raw and not self.env.context.get('persian_ignore_snapshot'):
            try:
                cfg = json.loads(snapshot_raw)
            except Exception:
                cfg = Profile._default_config_dict()
        else:
            # Tier 1b: Document-level profile -> Tier 2: Partner profile -> Tier 3: Company profile -> Tier 4: Default
            profile = (
                getattr(self, 'persian_profile_id', False)
                or getattr(self.partner_id, 'persian_profile_id', False)
                or getattr(self.company_id, 'persian_default_profile_id', False)
            )
            if not profile:
                profile = Profile.search([
                    ('is_default', '=', True),
                    '|', ('company_id', '=', self.company_id.id), ('company_id', '=', False),
                ], limit=1)
            cfg = profile._to_config_dict(doc_kind=doc_kind) if profile else Profile._default_config_dict()

            # Document-level template override (persian_template)
            doc_tpl = getattr(self, 'persian_template', False)
            if doc_tpl:
                cfg['template'] = doc_tpl

        # Company-level bank & footer fallback if empty in profile
        company = self.company_id or self.env.company
        if not cfg.get('bank_name') and getattr(company, 'persian_bank_name', False):
            cfg['bank_name'] = company.persian_bank_name
        if not cfg.get('bank_iban') and getattr(company, 'persian_bank_iban', False):
            cfg['bank_iban'] = company.persian_bank_iban
        if not cfg.get('bank_account') and getattr(company, 'persian_bank_account', False):
            cfg['bank_account'] = company.persian_bank_account
        if not cfg.get('bank_card') and getattr(company, 'persian_bank_card', False):
            cfg['bank_card'] = company.persian_bank_card
        if not cfg.get('footer_text') and getattr(company, 'persian_footer_text', False):
            cfg['footer_text'] = company.persian_footer_text

        # Runtime overrides (from context or report action)
        ctx_tpl = force_template or self.env.context.get('persian_template_override')
        if ctx_tpl:
            cfg['template'] = ctx_tpl
        if force_informal is not None:
            cfg['is_informal'] = bool(force_informal)
        elif self.env.context.get('persian_informal_override') is not None:
            cfg['is_informal'] = bool(self.env.context.get('persian_informal_override'))

        if cfg.get('is_informal'):
            cfg['show_seller_tax_info'] = False
            cfg['show_signature'] = False

        # Normalize font CSS string (all true-Unicode fonts with Latin + $ + Persian support)
        font_map = {
            'BYekan': "'B Yekan', 'vazirmatn-fd', 'Times New Roman', sans-serif",
            'BNazanin': "'vazirmatn-fd', 'B Yekan', 'Times New Roman', sans-serif",
            'BTitr': "'vazirmatn-fd', 'B Yekan', 'Times New Roman', sans-serif",
            'vazirmatn-fd': "'vazirmatn-fd', 'B Yekan', 'Times New Roman', sans-serif",
        }
        cfg['font_css'] = font_map.get(cfg.get('font_family'), font_map['vazirmatn-fd'])
        return cfg

    def _text_dir(self, text):
        if not text:
            return 'rtl'
        has_rtl = any('\u0600' <= ch <= '\u06FF' or '\uFB50' <= ch <= '\uFEFF' for ch in str(text))
        return 'rtl' if has_rtl else 'ltr'

    def _get_currency_label(self, currency):
        if not currency:
            return 'ریال'
        if currency.name == 'IRR':
            return 'ریال'
        if currency.name == 'IRT':
            return 'تومان'
        return currency.symbol or currency.name or 'ریال'

    def _get_col_count(self, cfg):
        count = 1  # Row index
        count += 1  # Item title
        if cfg.get('col_code'):
            count += 1
        if cfg.get('col_unit'):
            count += 1
        if cfg.get('col_qty'):
            count += 1
        if cfg.get('col_price_unit'):
            count += 1
        if cfg.get('col_gross'):
            count += 1
        if cfg.get('col_discount'):
            count += 1
        if cfg.get('col_after_discount'):
            count += 1
        if cfg.get('col_tax'):
            count += 1
        if cfg.get('col_total'):
            count += 1
        return count
