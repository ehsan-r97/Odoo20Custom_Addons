# -*- coding: utf-8 -*-
# Part of odoolearn_ai_integration.
# Developed by Sina Mohammadi (https://odoolearn.ir)
from odoo import api, fields, models
from odoo.exceptions import UserError
from .ai_provider_service import OdooLearnAIService, AVALAI_BASE_URL, GAPGPT_BASE_URL


class ResConfigSettings(models.TransientModel):
    """Adds OdooLearn AI configuration fields to General Settings."""

    _inherit = 'res.config.settings'

    odoolearn_ai_enabled = fields.Boolean(
        string="فعال‌سازی هوش مصنوعی اودولرن",
        config_parameter='odoolearn_ai.enabled',
        default=True,
        groups='base.group_system',
        help="با فعال‌سازی این گزینه، تمام درخواست‌های هوش مصنوعی اودو به ارائه‌دهنده انتخابی هدایت می‌شود.",
    )

    odoolearn_ai_provider = fields.Selection(
        selection=[
            ('avalai', 'AvalAI (اول آی‌آی - avalai.ir)'),
            ('gapgpt', 'GapGPT (گپ‌جی‌پی‌تی - gapgpt.app)'),
            ('custom', 'سرویس سفارشی (OpenAI-Compatible Custom)'),
        ],
        string="ارائه‌دهنده هوش مصنوعی (AI Provider)",
        config_parameter='odoolearn_ai.provider',
        default='avalai',
        required=True,
        groups='base.group_system',
        help="مشخص کنید API هوش مصنوعی از کدام سرویس‌دهنده تأمین شود.",
    )

    odoolearn_ai_avalai_api_key = fields.Char(
        string="کلید دسترسی AvalAI (API Key)",
        config_parameter='odoolearn_ai.avalai_api_key',
        groups='base.group_system',
        help="کلید دسترسی دریافتی از پنل AvalAI (https://chat.avalai.ir/platform/api-keys)",
    )

    odoolearn_ai_gapgpt_api_key = fields.Char(
        string="کلید دسترسی GapGPT (API Key)",
        config_parameter='odoolearn_ai.gapgpt_api_key',
        groups='base.group_system',
        help="کلید دسترسی دریافتی از پنل GapGPT (https://gapgpt.app)",
    )

    odoolearn_ai_custom_api_key = fields.Char(
        string="کلید دسترسی سرویس سفارشی (API Key)",
        config_parameter='odoolearn_ai.custom_api_key',
        groups='base.group_system',
        help="کلید دسترسی سرویس اختصاصی یا سازگار با OpenAI",
    )

    odoolearn_ai_custom_base_url = fields.Char(
        string="نشانی پایه سرویس سفارشی (Base URL)",
        config_parameter='odoolearn_ai.custom_base_url',
        default="https://api.openai.com/v1",
        groups='base.group_system',
        help="نشانی Endpoint سرویس (مثلاً https://api.openai.com/v1 یا نشانی لوکال Ollama/vLLM)",
    )

    odoolearn_ai_model = fields.Selection(
        selection=[
            ('deepseek-chat', 'DeepSeek Chat (بسیار اقتصادی و بهینه‌شده برای فارسی)'),
            ('deepseek-reasoner', 'DeepSeek Reasoner / R1 (مدل تحلیلی و استدلال گام‌به‌گام)'),
            ('gpt-4o-mini', 'GPT-4o Mini (سریع، کم‌هزینه و پرقدرت)'),
            ('gpt-4o', 'GPT-4o (مدل جامع پرچمدار OpenAI)'),
            ('gpt-4.1', 'GPT-4.1 (مدل پیشرفته جدید)'),
            ('gpt-5.6-sol', 'GPT-5.6 Sol'),
            ('gemini-2.5-flash', 'Google Gemini 2.5 Flash'),
        ],
        string="مدل پیش‌فرض هوش مصنوعی",
        config_parameter='odoolearn_ai.model',
        default='deepseek-chat',
        required=True,
        groups='base.group_system',
        help="مدلی که برای پردازش درخواست‌ها و چت‌بات استفاده می‌شود.",
    )

    def set_values(self):
        super().set_values()
        icp = self.env['ir.config_parameter'].sudo()
        # Ensure local/direct completions operate synchronously without webhook hanging
        icp.set_bool('ai.use_webhook', False)

        # Keep active API key synced to generic param for convenience
        provider = self.odoolearn_ai_provider or 'avalai'
        if provider == 'avalai':
            active_key = self.odoolearn_ai_avalai_api_key or ''
            icp.set_str('odoolearn_ai.base_url', AVALAI_BASE_URL)
        elif provider == 'gapgpt':
            active_key = self.odoolearn_ai_gapgpt_api_key or ''
            icp.set_str('odoolearn_ai.base_url', GAPGPT_BASE_URL)
        else:
            active_key = self.odoolearn_ai_custom_api_key or ''
            icp.set_str('odoolearn_ai.base_url', self.odoolearn_ai_custom_base_url or 'https://api.openai.com/v1')

        if active_key:
            icp.set_str('odoolearn_ai.api_key', active_key.strip())
            # Also keep backwards compatibility with avalai.api_key
            if provider == 'avalai':
                icp.set_str('avalai.api_key', active_key.strip())

    def action_test_odoolearn_ai_connection(self):
        """Test API connection to the selected AI provider."""
        self.ensure_one()
        # Save temporary values before testing if modified
        self.set_values()
        service = OdooLearnAIService(self.env)
        try:
            reply = service.test_connection()
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'ارتباط با هوش مصنوعی برقرار است',
                    'message': f'پاسخ تستی دریافت شد:\n"{reply}"',
                    'type': 'success',
                    'sticky': False,
                }
            }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'خطا در برقراری ارتباط با هوش مصنوعی',
                    'message': str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }
