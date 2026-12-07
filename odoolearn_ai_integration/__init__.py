# -*- coding: utf-8 -*-
# Part of odoolearn_ai_integration.
# Developed by Sina Mohammadi (https://odoolearn.ir)
import logging
from . import models

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Post initialization hook for OdooLearn AI Integration in Odoo 20."""
    icp = env['ir.config_parameter'].sudo()

    # Disable webhooks so direct LLM calls run synchronously on localhost
    icp.set_bool('ai.use_webhook', False)

    # Migrate prior AvalAI key if present
    old_avalai_key = icp.get_str('avalai.api_key')
    if old_avalai_key and not icp.get_str('odoolearn_ai.avalai_api_key'):
        icp.set_str('odoolearn_ai.avalai_api_key', old_avalai_key)
        icp.set_str('odoolearn_ai.api_key', old_avalai_key)
        icp.set_str('odoolearn_ai.provider', 'avalai')

    # Set default provider if unset
    if not icp.get_str('odoolearn_ai.provider'):
        icp.set_str('odoolearn_ai.provider', 'avalai')

    # Set default model if unset
    if not icp.get_str('odoolearn_ai.model'):
        icp.set_str('odoolearn_ai.model', 'deepseek-chat')

    _logger.info("OdooLearn AI Integration: Post init hook successfully completed.")
