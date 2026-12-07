import logging
from datetime import date, datetime

from odoo import fields, models
from .res_company import _gregorian_to_jalali, _is_persian_env

_logger = logging.getLogger(__name__)


class IrSequence(models.Model):
    _inherit = "ir.sequence"

    def _use_jalali_sequence_date(self):
        """Determine if sequence numbering should use Jalali date components.

        Decoupled from user language: checks company.jalali_calendar_enabled.
        For global sequences (company_id is False), uses the main company to prevent
        inconsistent sequence numbering when users switch active companies.
        """
        company = self.company_id
        if not company:
            try:
                company = self.env['res.company']._get_main_company()
            except Exception:
                company = self.env.ref('base.main_company', raise_if_not_found=False) or self.env.company

        if company and hasattr(company, "jalali_calendar_enabled"):
            return bool(company.jalali_calendar_enabled)
        return _is_persian_env(self.env)

    def _to_date(self, value):
        """Convert input to a timezone-aware local date uniformly."""
        if not value:
            return None
        if isinstance(value, datetime):
            # Apply user/company context timezone before extracting date
            try:
                return fields.Datetime.context_timestamp(self, value).date()
            except Exception:
                return value.date()
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            clean_str = value.replace("Z", "+00:00").strip()
            # If string is a pure Date (YYYY-MM-DD), parse directly without timezone shift
            if len(clean_str) == 10 and clean_str.count("-") == 2:
                try:
                    return date.fromisoformat(clean_str)
                except Exception:
                    pass
            # If string contains time components, apply timezone context
            try:
                dt = datetime.fromisoformat(clean_str)
                return fields.Datetime.context_timestamp(self, dt).date()
            except Exception:
                pass
            try:
                return datetime.fromisoformat(clean_str.split(" ")[0]).date()
            except Exception:
                return None
        return None

    def _jalali_parts_from_date(self, value):
        current = self._to_date(value)
        if not current:
            return None
        return _gregorian_to_jalali(current.year, current.month, current.day)

    def _interpolation_dict(self, date=None, date_range=None):
        try:
            values = super()._interpolation_dict(date=date, date_range=date_range)
        except AttributeError:
            values = {}
        if not self._use_jalali_sequence_date():
            return values

        target_date = date
        if not target_date and date_range and getattr(date_range, "date_from", None):
            target_date = date_range.date_from

        jalali = self._jalali_parts_from_date(target_date)
        if not jalali:
            return values

        jy, jm, jd = jalali
        values.update(
            {
                "year": f"{jy:04d}",
                "y": f"{jy % 100:02d}",
                "month": f"{jm:02d}",
                "day": f"{jd:02d}",
            }
        )
        return values

    def _get_prefix_suffix(self, date=None, date_range=None):
        if not self._use_jalali_sequence_date():
            return super()._get_prefix_suffix(date=date, date_range=date_range)

        target_date = date
        if not target_date and date_range and getattr(date_range, "date_from", None):
            target_date = date_range.date_from

        jalali = self._jalali_parts_from_date(target_date)
        if not jalali:
            return super()._get_prefix_suffix(date=date, date_range=date_range)

        prefix, suffix = super()._get_prefix_suffix(date=date, date_range=date_range)
        jy, jm, jd = jalali
        d = {
            "year": f"{jy:04d}",
            "y": f"{jy % 100:02d}",
            "month": f"{jm:02d}",
            "day": f"{jd:02d}",
        }
        try:
            if self.prefix:
                prefix = self.prefix % d
            if self.suffix:
                suffix = self.suffix % d
        except Exception as e:
            _logger.warning("Error formatting Jalali sequence prefix/suffix: %s", e)
        return prefix, suffix
