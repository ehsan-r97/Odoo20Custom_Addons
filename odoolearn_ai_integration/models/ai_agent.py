# -*- coding: utf-8 -*-
# Part of odoolearn_ai_integration.
# Developed by Sina Mohammadi (https://odoolearn.ir)
import datetime
import logging

try:
    import jdatetime
except ImportError:
    jdatetime = None

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

JALALI_MONTH_NAMES = {
    1: 'فروردین', 2: 'اردیبهشت', 3: 'خرداد',
    4: 'تیر', 5: 'مرداد', 6: 'شهریور',
    7: 'مهر', 8: 'آبان', 9: 'آذر',
    10: 'دی', 11: 'بهمن', 12: 'اسفند',
}

JALALI_MONTH_NUMS = {v: k for k, v in JALALI_MONTH_NAMES.items()}


class AIAgent(models.Model):
    """Extends ai.agent to inject dynamic Jalali calendar reference
    and deterministic Persian instructions.
    """

    _inherit = 'ai.agent'

    def _get_jalali_calendar_reference(self):
        """Generates dynamic, mathematically exact Persian (Jalali) to Gregorian
        mapping for the current and prior Jalali years to inject into AI system prompts.
        """
        if not jdatetime:
            return ""

        today_dt = datetime.date.today()
        today_j = jdatetime.date.fromgregorian(date=today_dt)
        y = today_j.year
        m = today_j.month

        lines = [
            "## Persian / Jalali Calendar Quick Reference (راهنمای تقویم شمسی و تبدیل تاریخ ایران):",
            f"Today in Iran: {today_j.strftime('%Y/%m/%d')} ({today_j.day} {JALALI_MONTH_NAMES.get(m, '')} {y})",
            "",
            f"### Months of Year {y} (تبدیل ماه‌های سال {y} شمسی به میلادی):",
        ]

        for m_idx in range(1, 13):
            days = 31 if m_idx <= 6 else (30 if m_idx <= 11 else (30 if jdatetime.date(y, 1, 1).isleap() else 29))
            s_j = jdatetime.date(y, m_idx, 1)
            e_j = jdatetime.date(y, m_idx, days)
            s_g = s_j.togregorian()
            e_g = e_j.togregorian()
            m_name = JALALI_MONTH_NAMES.get(m_idx, '')
            lines.append(f"- {m_name} ({y}/{m_idx:02d}/01 to {y}/{m_idx:02d}/{days:02d}) = {s_g.strftime('%Y-%m-%d')} to {e_g.strftime('%Y-%m-%d')}")

        # Also add previous year's months if querying past periods
        prev_y = y - 1
        lines.append(f"\n### Months of Previous Year {prev_y} (سال گذشته):")
        for m_idx in range(1, 13):
            days = 31 if m_idx <= 6 else (30 if m_idx <= 11 else (30 if jdatetime.date(prev_y, 1, 1).isleap() else 29))
            s_j = jdatetime.date(prev_y, m_idx, 1)
            e_j = jdatetime.date(prev_y, m_idx, days)
            s_g = s_j.togregorian()
            e_g = e_j.togregorian()
            m_name = JALALI_MONTH_NAMES.get(m_idx, '')
            lines.append(f"- {m_name} {prev_y} = {s_g.strftime('%Y-%m-%d')} to {e_g.strftime('%Y-%m-%d')}")

        lines.extend([
            "",
            "CRITICAL INSTRUCTIONS FOR SALES, ORDERS & INVOICES REPORTING IN PERSIAN:",
            "1. When the user asks for sales reports, totals, or product performance for ANY month or date range (e.g. 'گزارش فروش مهر ماه', 'فروش این ماه', 'پرفروش‌ترین کالاها', etc.), ALWAYS call the specialized tool 'ai_tool_get_sales_analytics'.",
            "2. DO NOT attempt to mentally sum amounts across orders or guess totals. Let the tool fetch exact database sums.",
            "3. Present the data returned by the tool in a clear, well-structured Persian markdown report with tables, formatted numbers (separated with commas), net sales, and top products.",
        ])

        return "\n".join(lines)

    def _get_instructions(self, extra_instructions=None, restrict_to_resources_override=None):
        """Append Jalali calendar guidance to instructions."""
        instructions = super()._get_instructions(
            extra_instructions=extra_instructions,
            restrict_to_resources_override=restrict_to_resources_override,
        )
        jalali_ref = self._get_jalali_calendar_reference()
        if jalali_ref:
            instructions = f"{instructions}\n\n<jalali_calendar_protocol>\n{jalali_ref}\n</jalali_calendar_protocol>"
        return instructions
