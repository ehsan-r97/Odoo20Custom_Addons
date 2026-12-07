# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

import json
import logging
import uuid

import requests

from . import moadian_crypto

_logger = logging.getLogger(__name__)

MOADIAN_BASE_URLS = {
    'production': 'https://tp.tax.gov.ir/requestsmanager/api/v2',
    'sandbox': 'https://sandboxrc.tax.gov.ir/requestsmanager/api/v2',
}

ERROR_PERSIAN_MAP = {
    401: 'خطای احراز هویت (401): کلید خصوصی، گواهی دیجیتال یا شناسه یکتای حافظه مالیاتی معتبر نیست.',
    403: 'خطای دسترسی (403): دسترسی به سرویس سامانه مودیان برای این حافظه مالیاتی مجاز نیست.',
    404: 'سرویس یا رکورد مورد نظر در سامانه مودیان یافت نشد (404).',
    408: 'زمان انتظار پاسخ از سرور سامانه مودیان به پایان رسید (Timeout).',
    429: 'تعداد درخواست‌ها بیش از حد مجاز است (Rate Limit). لطفاً چند لحظه بعد دوباره تلاش کنید.',
    500: 'خطای داخلی سرور سامانه مودیان (500). لطفاً دقایقی دیگر مجدداً تلاش کنید.',
    502: 'خطای درگاه ارتباطی سامانه مودیان (502 Bad Gateway).',
    503: 'سرویس سامانه مودیان موقتاً در دسترس نیست (503).',
}


class MoadianApiClient:
    """Client for Iranian Tax Authority Moadian System (API v2)."""

    def __init__(self, company):
        self.company = company
        self.env_mode = company.moadian_environment or 'mock'
        self.fiscal_id = (company.moadian_fiscal_id or '').strip().upper()
        self.private_key = company.moadian_private_key
        self.certificate = company.moadian_certificate
        self.tax_org_public_key = company.moadian_tax_org_public_key
        self.base_url = MOADIAN_BASE_URLS.get(self.env_mode, '')
        self.timeout = 30

    def _validate_credentials(self, require_org_key=True):
        if not self.fiscal_id or len(self.fiscal_id) != 6:
            raise ValueError("شناسه یکتای حافظه مالیاتی شرکت باید دقیقاً ۶ کاراکتر باشد.")
        if self.env_mode == 'mock':
            return
        if not self.private_key:
            raise ValueError("کلید خصوصی RSA مودی در تنظیمات سامانه مودیان شرکت وارد نشده است.")
        if require_org_key and not self.tax_org_public_key:
            raise ValueError("کلید عمومی سازمان امور مالیاتی در تنظیمات سامانه مودیان شرکت وارد نشده است.")

    def _get_nonce(self):
        if self.env_mode == 'mock':
            return f"mock-nonce-{uuid.uuid4().hex[:12]}"
        url = f"{self.base_url}/nonce"
        resp = requests.get(url, params={'timeToLive': 300}, timeout=self.timeout)
        if not resp.ok:
            msg = ERROR_PERSIAN_MAP.get(resp.status_code, f"خطا در دریافت Nonce از سامانه مودیان (کد {resp.status_code})")
            raise RuntimeError(f"{msg}\n{resp.text}")
        data = resp.json()
        return data.get('nonce')

    def _build_auth_headers(self):
        nonce = self._get_nonce()
        token_payload = {
            'nonce': nonce,
            'clientId': self.fiscal_id,
        }
        if self.private_key:
            token = moadian_crypto.sign_jws(token_payload, self.private_key, self.certificate)
        else:
            token = f"mock.jwt.{nonce}"
        return {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }

    def send_invoice(self, invoice_payload):
        """Sign, encrypt, and transmit an electronic invoice packet to Moadian API v2."""
        self._validate_credentials(require_org_key=True)
        uid = str(uuid.uuid4())

        # In mock mode, still exercise real JWS/JWE crypto if keys are present
        if self.private_key:
            signed_invoice = moadian_crypto.sign_jws(invoice_payload, self.private_key, self.certificate)
        else:
            signed_invoice = moadian_crypto.b64url_encode(json.dumps(invoice_payload, ensure_ascii=False))

        if self.tax_org_public_key:
            encrypted_packet = moadian_crypto.encrypt_jwe(signed_invoice, self.tax_org_public_key)
        else:
            encrypted_packet = signed_invoice

        packet_body = [{
            'payload': encrypted_packet,
            'header': {
                'requestTraceId': uid,
                'fiscalId': self.fiscal_id,
            },
        }]

        if self.env_mode == 'mock':
            ref_num = f"MOCK-{uuid.uuid4().hex[:16].upper()}"
            return {
                'success': True,
                'uid': uid,
                'reference_number': ref_num,
                'status': 'sent',
                'raw_response': {
                    'result': [{
                        'uid': uid,
                        'referenceNumber': ref_num,
                        'errorCode': None,
                        'errorDetail': None,
                    }],
                    'mock': True,
                },
                'error_message': False,
            }

        headers = self._build_auth_headers()
        url = f"{self.base_url}/invoice"
        resp = requests.post(url, json=packet_body, headers=headers, timeout=self.timeout)
        if not resp.ok:
            err_msg = ERROR_PERSIAN_MAP.get(resp.status_code, f"خطای ارتباطی سامانه مودیان (کد {resp.status_code})")
            return {
                'success': False,
                'uid': uid,
                'reference_number': False,
                'status': 'failed',
                'raw_response': resp.text,
                'error_message': f"{err_msg}\n{resp.text}",
            }

        data = resp.json()
        results = data.get('result') or []
        if not results:
            return {
                'success': False,
                'uid': uid,
                'reference_number': False,
                'status': 'failed',
                'raw_response': data,
                'error_message': "پاسخ خالی از سرور سامانه مودیان دریافت شد.",
            }

        first = results[0]
        if first.get('errorCode') or first.get('errorDetail'):
            return {
                'success': False,
                'uid': first.get('uid') or uid,
                'reference_number': first.get('referenceNumber') or False,
                'status': 'failed',
                'raw_response': data,
                'error_message': f"کد خطا: {first.get('errorCode')} - {first.get('errorDetail')}",
            }

        return {
            'success': True,
            'uid': first.get('uid') or uid,
            'reference_number': first.get('referenceNumber'),
            'status': 'sent',
            'raw_response': data,
            'error_message': False,
        }

    def inquiry_by_reference(self, reference_numbers):
        """Inquiry invoice status using Moadian referenceNumber(s)."""
        self._validate_credentials(require_org_key=False)
        if isinstance(reference_numbers, str):
            reference_numbers = [reference_numbers]

        if self.env_mode == 'mock':
            return {
                'success': True,
                'status': 'success',
                'raw_response': [{
                    'referenceNumber': ref,
                    'status': 'SUCCESS',
                    'data': {'error': [], 'warning': [], 'success': True},
                    'mock': True,
                } for ref in reference_numbers],
                'error_message': False,
            }

        headers = self._build_auth_headers()
        url = f"{self.base_url}/inquiry-by-reference-id"
        params = [('referenceIds', ref) for ref in reference_numbers]
        resp = requests.get(url, params=params, headers=headers, timeout=self.timeout)
        if not resp.ok:
            err_msg = ERROR_PERSIAN_MAP.get(resp.status_code, f"خطای استعلام از سامانه مودیان (کد {resp.status_code})")
            return {
                'success': False,
                'status': 'failed',
                'raw_response': resp.text,
                'error_message': f"{err_msg}\n{resp.text}",
            }

        data = resp.json()
        items = data if isinstance(data, list) else data.get('result', [data])
        first = items[0] if items else {}
        remote_status = (first.get('status') or '').upper()
        packet_data = first.get('data') or {}
        errors = packet_data.get('error') or []
        warnings = packet_data.get('warning') or []

        if remote_status == 'SUCCESS' and not errors:
            return {
                'success': True,
                'status': 'success',
                'raw_response': data,
                'error_message': self._format_warnings(warnings) if warnings else False,
            }
        elif remote_status in ('PENDING', 'IN_PROGRESS', ''):
            return {
                'success': True,
                'status': 'sent',
                'raw_response': data,
                'error_message': False,
            }
        else:
            return {
                'success': False,
                'status': 'failed',
                'raw_response': data,
                'error_message': self._format_errors(errors) or f"وضعیت سامانه مودیان: {remote_status}",
            }

    def get_fiscal_information(self):
        """Fetch taxpayer fiscal memory info to test connectivity."""
        self._validate_credentials(require_org_key=False)
        if self.env_mode == 'mock':
            return {
                'success': True,
                'message': f"اتصال آزمایشی (شبیه‌ساز آفلاین) برای حافظه مالیاتی {self.fiscal_id} با موفقیت برقرار شد.",
                'data': {'nameTrade': self.company.name, 'fiscalStatus': 'ACTIVE', 'mock': True},
            }
        headers = self._build_auth_headers()
        url = f"{self.base_url}/fiscal-information"
        resp = requests.get(url, params={'memoryId': self.fiscal_id}, headers=headers, timeout=self.timeout)
        if not resp.ok:
            err_msg = ERROR_PERSIAN_MAP.get(resp.status_code, f"خطای دریافت اطلاعات حافظه (کد {resp.status_code})")
            raise RuntimeError(f"{err_msg}\n{resp.text}")
        data = resp.json()
        return {
            'success': True,
            'message': f"اتصال به سامانه مودیان ({self.env_mode}) با موفقیت برقرار شد.",
            'data': data,
        }

    @staticmethod
    def _format_errors(errors):
        if not errors:
            return ''
        lines = []
        for e in errors:
            if isinstance(e, dict):
                lines.append(f"[{e.get('code', '')}] {e.get('message', '')}")
            else:
                lines.append(str(e))
        return '\n'.join(lines)

    @staticmethod
    def _format_warnings(warnings):
        if not warnings:
            return ''
        lines = ['هشدارهای سامانه مودیان:']
        for w in warnings:
            if isinstance(w, dict):
                lines.append(f"- [{w.get('code', '')}] {w.get('message', '')}")
            else:
                lines.append(f"- {w}")
        return '\n'.join(lines)
