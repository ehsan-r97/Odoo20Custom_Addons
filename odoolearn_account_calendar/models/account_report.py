from datetime import date as pydate, timedelta

from odoo import api, fields, models

from odoo.addons.odoolearn_general_calendar.models.res_company import (
    _gregorian_to_jalali,
    _is_persian_env,
    _jalali_month_length,
    _jalali_to_gregorian,
)


def _shift_jalali_date(value, years):
    year, month, day = _gregorian_to_jalali(value.year, value.month, value.day)
    target_year = year + years
    target_day = min(day, _jalali_month_length(target_year, month))
    return pydate(*_jalali_to_gregorian(target_year, month, target_day))


class AccountReport(models.Model):
    _inherit = "account.report"

    def _is_jalali_report_active(self):
        company = self.env.company
        return bool(company and getattr(company, "jalali_calendar_enabled", False) and _is_persian_env(self.env))

    @api.model
    def _compute_period_range(self, date, months_per_period, start_day, start_month):
        """Compute exact period range for Persian calendar when active."""
        if not self._is_jalali_report_active():
            return super()._compute_period_range(date, months_per_period, start_day, start_month)

        jy, jm, jd = _gregorian_to_jalali(date.year, date.month, date.day)

        if months_per_period == 1:
            date_from = pydate(*_jalali_to_gregorian(jy, jm, 1))
            date_to = pydate(*_jalali_to_gregorian(jy, jm, _jalali_month_length(jy, jm)))
            return date_from, date_to
        elif months_per_period == 3:
            quarter_start_month = ((jm - 1) // 3) * 3 + 1
            quarter_end_month = quarter_start_month + 2
            date_from = pydate(*_jalali_to_gregorian(jy, quarter_start_month, 1))
            date_to = pydate(*_jalali_to_gregorian(jy, quarter_end_month, _jalali_month_length(jy, quarter_end_month)))
            return date_from, date_to
        elif months_per_period == 12:
            fy_dates = self.env.company.compute_fiscalyear_dates(date)
            return fy_dates["date_from"], fy_dates["date_to"]

        return super()._compute_period_range(date, months_per_period, start_day, start_month)

    def _infer_period_type_from_dates(self, options, date_from, date_to):
        """Infer period type accurately respecting Persian calendar and fiscal year bounds."""
        if not self._is_jalali_report_active():
            return super()._infer_period_type_from_dates(options, date_from, date_to)

        def match_date(dt_from, dt_to):
            if date_from:
                return (dt_from, dt_to) == (date_from, date_to)
            else:
                return dt_to == date_to

        fy_dates = self.env.company.compute_fiscalyear_dates(date_to)
        fiscal_year_match = match_date(fy_dates["date_from"], fy_dates["date_to"])

        jy, _, _ = _gregorian_to_jalali(date_to.year, date_to.month, date_to.day)
        cal_start = pydate(*_jalali_to_gregorian(jy, 1, 1))
        cal_end = pydate(*_jalali_to_gregorian(jy, 12, _jalali_month_length(jy, 12)))
        calendar_year_match = match_date(cal_start, cal_end)

        if (fiscal_year_match and self.use_fiscal_periods) or (calendar_year_match and not self.use_fiscal_periods):
            return "year"

        filters = options.get("filter_date", {}).get("filters", {})
        if "month" in filters and match_date(*self._get_period_dates(options, date_to, "month")):
            return "month"

        if "quarter" in filters and match_date(*self._get_period_dates(options, date_to, "quarter")):
            return "quarter"

        if not date_from and fields.Date.context_today(self) == date_to:
            return "today"

        for filter_key, filter_dict in options.get("filter_date", {}).get("filters", {}).items():
            custom_ranges = filter_dict.get("custom_ranges")
            custom_range_match = self._find_custom_range_in_period(custom_ranges, date_to) if custom_ranges else None
            if custom_range_match and match_date(custom_range_match[0], custom_range_match[1]):
                return filter_key

        return "custom"

    @api.model
    def _get_dates_previous_year(self, options, period_vals):
        """Shift the period to the previous Jalali year."""
        if not self._is_jalali_report_active():
            return super()._get_dates_previous_year(options, period_vals)

        period_type = period_vals.get("period_type", "custom")
        date_from = fields.Date.to_date(period_vals.get("date_from")) if period_vals.get("date_from") else None
        date_to = fields.Date.to_date(period_vals["date_to"])

        if period_type == "month":
            jy, jm, _ = _gregorian_to_jalali(date_to.year, date_to.month, date_to.day)
            date_from = pydate(*_jalali_to_gregorian(jy - 1, jm, 1))
            date_to = pydate(*_jalali_to_gregorian(jy - 1, jm, _jalali_month_length(jy - 1, jm)))
        elif period_type == "quarter":
            jy, jm, _ = _gregorian_to_jalali(date_to.year, date_to.month, date_to.day)
            quarter_start_month = ((jm - 1) // 3) * 3 + 1
            quarter_end_month = quarter_start_month + 2
            date_from = pydate(*_jalali_to_gregorian(jy - 1, quarter_start_month, 1))
            date_to = pydate(*_jalali_to_gregorian(jy - 1, quarter_end_month, _jalali_month_length(jy - 1, quarter_end_month)))
        elif period_type == "year":
            jy, _, _ = _gregorian_to_jalali(date_to.year, date_to.month, date_to.day)
            date_from = pydate(*_jalali_to_gregorian(jy - 1, 1, 1))
            date_to = pydate(*_jalali_to_gregorian(jy - 1, 12, _jalali_month_length(jy - 1, 12)))
        elif period_type == "fiscalyear":
            prev_fy = self.env.company.compute_fiscalyear_dates(
                date_from - timedelta(days=1) if date_from else date_to - timedelta(days=365)
            )
            date_from = prev_fy["date_from"]
            date_to = prev_fy["date_to"]
        else:
            date_from = _shift_jalali_date(date_from, -1) if date_from else None
            date_to = _shift_jalali_date(date_to, -1)

        return self._build_date_dict(options, date_from, date_to, period_type, fallback_from=period_vals.get("fallback_from"))

    @api.model
    def _build_date_label(self, options, range_mode, date_from, date_to, start_day=1, start_month=1, complete=False):
        if not self._is_jalali_report_active():
            return super()._build_date_label(options, range_mode, date_from, date_to, start_day=start_day, start_month=start_month, complete=complete)

        if not date_to:
            return ""

        company = self.env.company
        digits = getattr(company, 'jalali_calendar_digits', 'persian')
        trans_table = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹') if digits == 'persian' else None

        def _fmt(val):
            s = str(val)
            return s.translate(trans_table) if trans_table else s

        jy_to, jm_to, jd_to = _gregorian_to_jalali(date_to.year, date_to.month, date_to.day)

        if not range_mode or not date_from:
            date_to_str = f"{_fmt(jy_to)}/{_fmt(f'{jm_to:02d}')}/{_fmt(f'{jd_to:02d}')}"
            return self.env._("تا تاریخ %(date_to)s", date_to=date_to_str)

        jy_from, jm_from, jd_from = _gregorian_to_jalali(date_from.year, date_from.month, date_from.day)

        # Check full year (1 Farvardin to 29/30 Esfand or fiscal year match)
        fy_dates = self.env.company.compute_fiscalyear_dates(date_to)
        is_fy = (date_from == fy_dates['date_from'] and date_to == fy_dates['date_to'])
        is_cal_year = (jy_from == jy_to and jm_from == 1 and jd_from == 1 and jm_to == 12 and jd_to == _jalali_month_length(jy_to, 12))

        if is_fy or is_cal_year:
            return _fmt(jy_to)

        month_names = [
            "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
            "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"
        ]
        season_names = ["بهار", "تابستان", "پاییز", "زمستان"]

        # Check full quarter
        is_quarter = (
            jy_from == jy_to
            and jm_from in (1, 4, 7, 10)
            and jm_to == jm_from + 2
            and jd_from == 1
            and jd_to == _jalali_month_length(jy_to, jm_to)
        )
        if is_quarter:
            jq = ((jm_to - 1) // 3) + 1
            season_name = season_names[jq - 1] if 1 <= jq <= 4 else ""
            return f"{season_name} {_fmt(jy_to)}"

        # Check full month
        is_month = (
            jy_from == jy_to
            and jm_from == jm_to
            and jd_from == 1
            and jd_to == _jalali_month_length(jy_to, jm_to)
        )
        if is_month:
            month_name = month_names[jm_to - 1] if 1 <= jm_to <= 12 else ""
            return f"{month_name} {_fmt(jy_to)}"

        # Generic date range
        d_from_str = f"{_fmt(jy_from)}/{_fmt(f'{jm_from:02d}')}/{_fmt(f'{jd_from:02d}')}"
        d_to_str = f"{_fmt(jy_to)}/{_fmt(f'{jm_to:02d}')}/{_fmt(f'{jd_to:02d}')}"
        return f"{d_from_str} - {d_to_str}"

