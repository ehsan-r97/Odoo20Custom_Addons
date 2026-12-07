# -*- coding: utf-8 -*-
# Part of odoolearn_ai_integration.
# Developed by Sina Mohammadi (https://odoolearn.ir)
import logging
import re
from markupsafe import Markup

from odoo import api, fields, models
from odoo.tools import html_sanitize
from odoo.addons.ai.utils import ai_utils
from odoo.addons.ai.utils.ai_utils import get_text_from_parts, markdown_format
from .ai_provider_service import OdooLearnAIService, RTL_CHAR_RE

_logger = logging.getLogger(__name__)

# Save original transport functions
_orig_call_odoo_ai_transport = ai_utils.call_odoo_ai_transport
_orig_call_odoo_ai = ai_utils.call_odoo_ai


def patched_call_odoo_ai_transport(connection, route, params, timeout=30, *, raise_user_error=True):
    """Intercept AI calls in Odoo 20 transport and route to AvalAI/GapGPT if enabled."""
    if route in ("1/get_completions_sync", "1/get_completions"):
        # We need an env to check config; if connection has no env, we'll try to find from context or fallback
        # In Odoo 20, call_odoo_ai passes env, but call_odoo_ai_transport doesn't directly carry env.
        # Let's check thread-local or fallback.
        pass

    return _orig_call_odoo_ai_transport(
        connection, route, params, timeout=timeout, raise_user_error=raise_user_error
    )


class AiSession(models.Model):
    """Extends ai.session to provide RTL rendering, Jalali date context,
    and automatic routing of completions to AvalAI & GapGPT.
    """

    _inherit = 'ai.session'

    def _get_completions(self, messages, instructions, tools=None, timeout=60, **options):
        """Override _get_completions to directly route to OdooLearn AI when configured."""
        service = OdooLearnAIService(self.env)
        if service.is_configured():
            params = {
                'messages': messages,
                'instructions': instructions,
                'tools': tools,
                **options,
            }
            return service.chat_completions(params, timeout=timeout)

        return super()._get_completions(
            messages, instructions, tools=tools, timeout=timeout, **options
        )

    def _save_and_submit_request(
        self, payload, *, callback_type,
        request_round, request_round_limit,
        state,
    ) -> None:
        """Ensure synchronous execution on localhost / when OdooLearn AI is active."""
        service = OdooLearnAIService(self.env)
        if service.is_configured():
            # Force synchronous execution so no unreachable webhook is called
            icp = self.env['ir.config_parameter'].sudo()
            if icp.get_bool('ai.use_webhook', True):
                icp.set_bool('ai.use_webhook', False)

        return super()._save_and_submit_request(
            payload,
            callback_type=callback_type,
            request_round=request_round,
            request_round_limit=request_round_limit,
            state=state,
        )

    def _format_final_message(self, response_parts):
        """Apply full RTL formatting and Persian styling to the final assistant message."""
        res = super()._format_final_message(response_parts)
        for part in res:
            if part.get('type') == 'text' and part.get('text'):
                text = part['text']
                if RTL_CHAR_RE.search(text) and 'o_ai_chat_rtl' not in text:
                    part['text'] = (
                        f'<div class="o_ai_chat_rtl" dir="rtl" style="direction: rtl; '
                        f'text-align: right; unicode-bidi: plaintext;">{text}</div>'
                    )
        return res

    def _get_context_input(self, rag_context):
        """Inject Jalali date and calendar reference into session current context."""
        context_str = super()._get_context_input(rag_context)
        agent = self.agent_id
        if agent and hasattr(agent, '_get_jalali_calendar_reference'):
            jalali_ref = agent._get_jalali_calendar_reference()
            if jalali_ref:
                context_str = f"{context_str}\n\n{jalali_ref}"
        return context_str


# Monkey patch call_odoo_ai at the module level for sync calls
def patched_call_odoo_ai(env, route, params, add_iap_token=True, timeout=60):
    if route in ("1/get_completions_sync", "1/get_completions"):
        service = OdooLearnAIService(env)
        if service.is_configured():
            return service.chat_completions(params, timeout=timeout)

    return _orig_call_odoo_ai(env, route, params, add_iap_token=add_iap_token, timeout=timeout)


ai_utils.call_odoo_ai = patched_call_odoo_ai
