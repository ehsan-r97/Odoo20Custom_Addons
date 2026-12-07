# -*- coding: utf-8 -*-
# Part of odoolearn_ai_integration.
# Developed by Sina Mohammadi (https://odoolearn.ir)
# Compatible with Odoo 20.0 Enterprise & Community
import copy
import json
import logging
import re
import time
import requests

from odoo import _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

# Default Endpoints
AVALAI_BASE_URL = "https://api.avalai.ir/v1"
GAPGPT_BASE_URL = "https://api.gapgpt.app/v1"

# Known model aliases
MODEL_ALIASES = {
    "deepseek-v3": "deepseek-chat",
    "deepseek-r1": "deepseek-reasoner",
    "gemini-1.5-flash": "gemini-2.5-flash",
    "gemini-2.0-flash": "gemini-2.5-flash",
}

# Reasoning models that do not accept temperature != 1 or temperature parameter
REASONING_MODELS = {"deepseek-reasoner", "o1", "o1-mini", "o3", "o3-mini", "r1"}

# Regex for Persian / Arabic characters
RTL_CHAR_RE = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]')


def _to_plain_text(content):
    """Convert any Odoo AI content format to plain text string."""
    if not content:
        return ""
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                parts.append(item.get("text") or item.get("input_text") or "")
            elif isinstance(item, str):
                parts.append(item)
        content = "\n".join(parts)
    content = str(content)
    # Strip HTML tags
    content = re.sub(r'<[^>]+>', '', content)
    return content.strip()


def _fix_schema(schema: dict) -> dict:
    """Recursively ensure all object schemas comply with OpenAI / AvalAI strict mode:
    - additionalProperties = False on every object
    - all properties in 'required'
    """
    if not isinstance(schema, dict):
        return schema
    fixed = copy.deepcopy(schema)

    def _fix_node(node):
        if not isinstance(node, dict):
            return node
        node_type = node.get("type")
        if node_type == "object" or "properties" in node:
            node["additionalProperties"] = False
            props = node.get("properties", {})
            if props:
                existing_req = set(node.get("required") or [])
                node["required"] = list(existing_req | set(props.keys()))
            for p_schema in props.values():
                _fix_node(p_schema)
        if "items" in node:
            _fix_node(node["items"])
        for sub_key in ("anyOf", "oneOf", "allOf"):
            for sub in node.get(sub_key, []):
                _fix_node(sub)
        return node

    return _fix_node(fixed)


def translate_ai_error(err, provider="avalai", current_model=""):
    """Converts English API errors from AvalAI, GapGPT, or OpenAI proxy into clear,
    actionable Persian error messages with helpful instructions.
    """
    err_str = str(err).lower()
    provider_title = "AvalAI (اول آی‌آی)" if provider == "avalai" else ("GapGPT (گپ‌جی‌پی‌تی)" if provider == "gapgpt" else "سرویس هوش مصنوعی")

    # 1. Quota / Credit / Balance exhausted
    if any(k in err_str for k in ("credit has been exhausted", "quota_exceeded", "insufficient_quota", "not enough credit", "top up your account", "ava.al/billing", "billing", "exhausted", "402", "balance")):
        billing_url = "https://ava.al/billing" if provider == "avalai" else "https://gapgpt.app"
        return UserError(
            f"اعتبار حساب {provider_title} شما به پایان رسیده است.\n\n"
            f"برای ادامه استفاده از هوش مصنوعی، لطفاً موجودی حساب خود را در نشانی زیر شارژ فرمایید:\n"
            f"🌐 {billing_url}"
        )

    # 2. Invalid or missing API key / Unauthorized
    if any(k in err_str for k in ("invalid api key", "incorrect api key", "unauthorized", "invalid_api_key", "authentication", "401")):
        keys_url = "https://chat.avalai.ir/platform/api-keys" if provider == "avalai" else "https://gapgpt.app"
        return UserError(
            f"کلید دسترسی (API Key) وارد شده برای {provider_title} نامعتبر است.\n\n"
            f"لطفاً کلید معتبر خود را از پنل کاربری ({keys_url}) دریافت نموده و در منوی تنظیمات > تنظیمات عمومی > هوش مصنوعی اودولرن وارد فرمایید."
        )

    # 3. Rate Limit / Too many requests
    if any(k in err_str for k in ("rate limit", "too many requests", "requests per minute", "tokens per minute", "429")):
        return UserError(
            "تعداد درخواست‌ها به سرویس هوش مصنوعی بیش از حد مجاز در دقیقه است (Rate Limit).\n\n"
            "لطفاً چند لحظه تأمل نموده و مجدداً تلاش فرمایید."
        )

    # 4. Context length / Token limit exceeded
    if any(k in err_str for k in ("context length", "maximum context", "token limit", "too long", "max_tokens")):
        return UserError(
            "حجم پیام‌های گفتگو یا داده‌های پیوست بیش از ظرفیت مجاز مدل است.\n\n"
            "لطفاً یک گفتگوی جدید باز کرده یا متن درخواست را خلاصه‌تر فرمایید."
        )

    # 5. Connection Timeout
    if any(k in err_str for k in ("timed out", "timeout", "connection error", "failed to connect", "name resolution")):
        return UserError(
            f"خطا در برقراری ارتباط با سرور {provider_title} (تایم‌اوت شبکه).\n\n"
            "لطفاً اتصال اینترنت سرور را بررسی کرده و چند لحظه بعد مجدداً امتحان نمایید."
        )

    # 6. Service Overload / Maintenance / 502 / 503 / 504
    if any(k in err_str for k in ("overload", "maintenance", "502", "503", "504", "temporarily unavailable")):
        return UserError(
            f"سرورهای سرویس‌دهنده {provider_title} موقتاً با بار ترافیکی بالا یا به‌روزرسانی مواجه هستند.\n\n"
            "لطفاً دقایقی دیگر مجدداً تلاش فرمایید."
        )

    # 7. Model not found
    if any(k in err_str for k in ("does not exist", "not found", "no such model")):
        return UserError(
            f"مدل هوش مصنوعی '{current_model}' در سرویس {provider_title} در دسترس نیست یا پشتیبانی نمی‌شود.\n\n"
            "لطفاً در منوی تنظیمات، مدل را روی 'deepseek-chat' یا 'gpt-4o-mini' قرار دهید."
        )

    clean_msg = str(err).removeprefix("UserError:").strip()
    return UserError(f"خطا در ارتباط با {provider_title}:\n\n{clean_msg}")


class OdooLearnAIService:
    """Service to communicate with AvalAI, GapGPT, or Custom OpenAI endpoints."""

    def __init__(self, env):
        self.env = env
        icp = env["ir.config_parameter"].sudo()
        self.enabled = icp.get_bool("odoolearn_ai.enabled", default=True)
        self.provider = icp.get_str("odoolearn_ai.provider") or "avalai"

        # Determine API key based on provider
        if self.provider == "avalai":
            self.api_key = (
                icp.get_str("odoolearn_ai.avalai_api_key")
                or icp.get_str("odoolearn_ai.api_key")
                or icp.get_str("avalai.api_key")
                or ""
            ).strip()
            self.base_url = (
                icp.get_str("odoolearn_ai.base_url")
                or icp.get_str("avalai.base_url")
                or AVALAI_BASE_URL
            ).strip().rstrip("/")
            self.model = icp.get_str("odoolearn_ai.model") or "deepseek-chat"

        elif self.provider == "gapgpt":
            self.api_key = (
                icp.get_str("odoolearn_ai.gapgpt_api_key")
                or icp.get_str("odoolearn_ai.api_key")
                or ""
            ).strip()
            self.base_url = (
                icp.get_str("odoolearn_ai.base_url")
                or GAPGPT_BASE_URL
            ).strip().rstrip("/")
            self.model = icp.get_str("odoolearn_ai.model") or "gpt-4o-mini"

        else:  # Custom
            self.api_key = (
                icp.get_str("odoolearn_ai.custom_api_key")
                or icp.get_str("odoolearn_ai.api_key")
                or ""
            ).strip()
            self.base_url = (
                icp.get_str("odoolearn_ai.custom_base_url")
                or icp.get_str("odoolearn_ai.base_url")
                or "https://api.openai.com/v1"
            ).strip().rstrip("/")
            self.model = icp.get_str("odoolearn_ai.model") or "gpt-4o-mini"

        # Normalize model aliases
        bare_model = self.model.removeprefix("avalai/").removeprefix("gapgpt/")
        self.model = MODEL_ALIASES.get(bare_model, bare_model)

    def is_configured(self):
        return bool(self.enabled and self.api_key)

    def _convert_odoo20_messages_to_openai(self, instructions, messages):
        """Convert Odoo 20 AI messages format to standard OpenAI messages list."""
        openai_messages = []

        # 1. System Instructions
        if instructions:
            openai_messages.append({
                "role": "system",
                "content": str(instructions).strip()
            })

        # 2. History & Current messages
        for msg in (messages or []):
            if not isinstance(msg, dict):
                continue
            role = msg.get("role")
            content_parts = msg.get("content", [])

            if role == "user":
                text_chunks = []
                for part in content_parts:
                    if not isinstance(part, dict):
                        if isinstance(part, str):
                            text_chunks.append(part)
                        continue
                    part_type = part.get("type")
                    if part_type == "text":
                        text_chunks.append(part.get("text") or "")
                    elif part_type == "tool_result":
                        # In OpenAI format, tool result is an independent message with role='tool'
                        res = part.get("result", "")
                        if isinstance(res, list):
                            res_text = "\n".join(
                                p.get("text", "") for p in res if isinstance(p, dict) and p.get("type") == "text"
                            )
                        elif isinstance(res, dict):
                            res_text = json.dumps(res, ensure_ascii=False)
                        else:
                            res_text = str(res)
                        openai_messages.append({
                            "role": "tool",
                            "tool_call_id": part.get("tool_call_id", ""),
                            "content": res_text or "success"
                        })
                if text_chunks:
                    openai_messages.append({
                        "role": "user",
                        "content": "\n".join(text_chunks)
                    })

            elif role == "assistant":
                text_chunks = []
                tool_calls = []
                for part in content_parts:
                    if not isinstance(part, dict):
                        if isinstance(part, str):
                            text_chunks.append(part)
                        continue
                    part_type = part.get("type")
                    if part_type == "text":
                        text_chunks.append(part.get("text") or "")
                    elif part_type == "tool_call":
                        args = part.get("args") or {}
                        args_str = json.dumps(args, ensure_ascii=False) if isinstance(args, (dict, list)) else str(args)
                        tool_calls.append({
                            "id": part.get("call_id") or f"call_{int(time.time()*1000)}",
                            "type": "function",
                            "function": {
                                "name": part.get("name", ""),
                                "arguments": args_str,
                            }
                        })
                asst_msg = {"role": "assistant"}
                asst_msg["content"] = "\n".join(text_chunks) if text_chunks else None
                if tool_calls:
                    asst_msg["tool_calls"] = tool_calls
                openai_messages.append(asst_msg)

            elif role == "system":
                txt = _to_plain_text(content_parts)
                if txt:
                    openai_messages.append({"role": "system", "content": txt})

        return openai_messages

    def _convert_odoo20_tools_to_openai(self, tools):
        """Convert Odoo 20 tools list to OpenAI function calling tools."""
        if not tools:
            return None
        openai_tools = []
        for tool in tools:
            name = tool.get("name", "")
            desc = tool.get("instructions", "") or ""
            schema = tool.get("schema") or {"type": "object", "properties": {}}
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": desc,
                    "parameters": _fix_schema(schema),
                    "strict": True,
                }
            })
        return openai_tools or None

    def _convert_openai_response_to_odoo20(self, raw_data, requested_model):
        """Convert OpenAI response format to Odoo 20 AssistantMessage format."""
        choices = raw_data.get("choices") or []
        if not choices:
            return {
                "role": "assistant",
                "content": [{"type": "text", "text": "پاسخی از مدل هوش مصنوعی دریافت نشد."}],
                "provider_metadata": {"model": requested_model}
            }

        choice = choices[0]
        msg = choice.get("message") or {}
        content_parts = []

        # 1. Text response
        text_content = msg.get("content") or ""
        if text_content:
            content_parts.append({
                "type": "text",
                "text": text_content,
            })

        # 2. Tool calls
        if msg.get("tool_calls"):
            for tc in msg["tool_calls"]:
                fn = tc.get("function") or {}
                raw_args = fn.get("arguments") or "{}"
                try:
                    parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
                except Exception:
                    parsed_args = {}
                content_parts.append({
                    "type": "tool_call",
                    "name": fn.get("name", ""),
                    "args": parsed_args,
                    "call_id": tc.get("id", ""),
                })

        return {
            "role": "assistant",
            "content": content_parts,
            "provider_metadata": {"model": raw_data.get("model") or requested_model}
        }

    def chat_completions(self, params, timeout=120):
        """Call the configured AI provider's /chat/completions endpoint."""
        if not self.api_key:
            raise UserError(
                f"کلید دسترسی (API Key) سرویس {self.provider.upper()} تنظیم نشده است.\n\n"
                "لطفاً از مسیر تنظیمات عمومی > هوش مصنوعی اودولرن کلید API خود را وارد نمایید."
            )

        instructions = params.get("instructions") or ""
        messages = params.get("messages") or []
        tools = params.get("tools")
        schema = params.get("schema")

        openai_messages = self._convert_odoo20_messages_to_openai(instructions, messages)
        openai_tools = self._convert_odoo20_tools_to_openai(tools)

        target_model = self.model
        body = {
            "model": target_model,
            "messages": openai_messages,
        }

        # Temperature (skip for reasoning models like deepseek-reasoner, o1, etc.)
        if target_model not in REASONING_MODELS:
            body["temperature"] = 0.5

        if openai_tools:
            body["tools"] = openai_tools
            body["parallel_tool_calls"] = True

        if schema:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "response",
                    "schema": _fix_schema(schema),
                    "strict": True,
                }
            }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Odoo/20.0 OdooLearn-AI-Integration/1.0",
        }

        url = f"{self.base_url}/chat/completions"
        _logger.info("OdooLearn AI: Requesting %s with model %s (%d messages, %d tools)",
                     url, target_model, len(openai_messages), len(openai_tools or []))

        last_error = None
        for attempt in range(3):
            try:
                resp = requests.post(url, headers=headers, json=body, timeout=timeout)
                if resp.status_code == 200:
                    raw_data = resp.json()
                    assistant_msg = self._convert_openai_response_to_odoo20(raw_data, target_model)
                    return {"result": assistant_msg}

                # If non-200, check for model fallback
                err_text = resp.text
                _logger.warning("OdooLearn AI API Error (Status %d): %s", resp.status_code, err_text)

                if any(k in err_text.lower() for k in ("does not exist", "not found", "no such model")) and body["model"] != "gpt-4o-mini":
                    _logger.warning("OdooLearn AI: Model '%s' not found. Falling back to gpt-4o-mini.", body["model"])
                    body["model"] = "gpt-4o-mini"
                    continue

                if resp.status_code in (502, 503, 504) and attempt < 2:
                    time.sleep(2)
                    continue

                raise translate_ai_error(err_text, provider=self.provider, current_model=target_model)

            except requests.exceptions.RequestException as e:
                _logger.exception("OdooLearn AI network exception on attempt %d: %s", attempt + 1, e)
                last_error = e
                if attempt < 2:
                    time.sleep(2)
                    continue
                raise translate_ai_error(e, provider=self.provider, current_model=target_model)

        raise translate_ai_error(last_error or "عدم دریافت پاسخ از سرور هوش مصنوعی", provider=self.provider, current_model=target_model)

    def test_connection(self):
        """Test API connection with a minimal prompt."""
        test_params = {
            "instructions": "شما یک دستیار هوشمند در اودو هستید.",
            "messages": [
                {
                    "role": "user",
                    "content": [{"type": "text", "text": "سلام! لطفاً در یک جمله کوتاه بگو آماده هستی."}]
                }
            ]
        }
        res = self.chat_completions(test_params, timeout=30)
        output_parts = res.get("result", {}).get("content", [])
        reply = "".join(p.get("text", "") for p in output_parts if p.get("type") == "text")
        return reply or "اتصال با موفقیت برقرار شد."
