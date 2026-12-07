# -*- coding: utf-8 -*-
"""
Monkey-patch babel.dates.format_date / format_datetime
so that when the locale is Persian (fa / fa_IR), the output uses the
Jalali (Solar Hijri) calendar instead of the Gregorian calendar.

This fixes read_group labels in Pivot, Graph, and any other server-side
code that calls babel.dates.format_date with a Persian locale.

The patch is applied at import time — no Odoo model is needed.
"""
import re
import logging
from datetime import date as pydate, datetime, timezone
try:
    import zoneinfo
except ImportError:
    from backports import zoneinfo

import babel.dates

_logger = logging.getLogger(__name__)

# ─── Jalali month names ──────────────────────────────────────────────────────

JALALI_MONTHS_LONG = [
    "فروردین", "اردیبهشت", "خرداد",
    "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر",
    "دی", "بهمن", "اسفند",
]

JALALI_MONTHS_SHORT = JALALI_MONTHS_LONG
JALALI_SEASONS = ["بهار", "تابستان", "پاییز", "زمستان"]

JALALI_WEEKDAYS = [
    "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنج‌شنبه", "جمعه", "شنبه", "یکشنبه",
]

# ─── Gregorian → Jalali conversion ───────────────────────────────────────────

def _gregorian_to_jalali(gy, gm, gd):
    """Pure-python Gregorian → Jalali (Solar Hijri) conversion."""
    special_days = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621

    diff_year = gy + 1 if gm > 2 else gy
    days = (
        365 * gy
        + int((diff_year + 3) / 4)
        - int((diff_year + 99) / 100)
        + int((diff_year + 399) / 400)
        - 80
        + gd
        + special_days[gm - 1]
    )

    jy += 33 * int(days / 12053)
    days %= 12053
    jy += 4 * int(days / 1461)
    days %= 1461

    if days > 365:
        jy += int((days - 1) / 365)
        days = (days - 1) % 365

    jm = 1 + int(days / 31) if days < 186 else 7 + int((days - 186) / 30)
    jd = 1 + (days % 31 if days < 186 else (days - 186) % 30)
    return jy, jm, jd


def _raw_jalali_to_gregorian(jy, jm, jd):
    jy += 1595
    days = -355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
    if jm < 7:
        days += (jm - 1) * 31
    else:
        days += ((jm - 7) * 30) + 186

    gy = 400 * (days // 146097)
    days %= 146097

    if days > 36524:
        gy += 100 * ((days - 1) // 36524)
        days = (days - 1) % 36524
        if days >= 365:
            days += 1

    gy += 4 * (days // 1461)
    days %= 1461

    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365

    gd = days + 1
    is_leap = (gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)
    sal_a = [0, 31, 29 if is_leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    while gm <= 12 and gd > sal_a[gm]:
        gd -= sal_a[gm]
        gm += 1

    return gy, gm, gd


def _jalali_quarter(month):
    if month <= 3:
        return 1
    elif month <= 6:
        return 2
    elif month <= 9:
        return 3
    return 4


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _is_persian_locale(locale):
    """Check if the babel locale is Persian or company has Jalali calendar active."""
    locale_str = str(locale) if locale else ''
    if locale_str.startswith('fa'):
        return True
    try:
        from odoo.http import request
        if request and hasattr(request, 'env') and request.env:
            company = request.env.company
            if company and getattr(company, 'jalali_calendar_enabled', False):
                return True
    except Exception:
        pass
    return False


def _format_jalali(fmt, jy, jm, jd, dt_obj=None):
    """
    Format a Jalali date using an LDML/babel-style format string.
    Safely preserves quoted literal substrings (e.g. 'W', 'at', 'ساعت')
    without corrupting them during token replacement.
    """
    # Step 1: Extract quoted literals and escaped quotes
    literals = []

    def _save_literal(match):
        text = match.group(0)
        if text == "''":
            val = "'"
        else:
            val = text[1:-1].replace("''", "'")
        idx = len(literals)
        literals.append(val)
        return f"\x00LIT_{idx}\x00"

    # Match escaped quotes '' or single-quoted literals '...'
    result = re.sub(r"''|'[^']*'", _save_literal, fmt)

    # Step 2: Format non-literal tokens
    # Weekday tokens
    if dt_obj and hasattr(dt_obj, 'weekday'):
        weekday_name = JALALI_WEEKDAYS[dt_obj.weekday()]
        result = re.sub(r'E{1,6}', weekday_name, result)
        result = re.sub(r'c{1,6}', weekday_name, result)

    # Week of year (w / ww)
    if 'w' in result:
        day_of_year = jd + ((jm - 1) * 31 if jm <= 6 else 6 * 31 + (jm - 7) * 30)
        farvardin1_g = _raw_jalali_to_gregorian(jy, 1, 1)
        # Saturday is day 0 in Iran week
        farvardin1_weekday = (pydate(*farvardin1_g).weekday() + 2) % 7
        week_number = (day_of_year - 1 + farvardin1_weekday) // 7 + 1
        result = re.sub(r'ww', f'{week_number:02d}', result)
        result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])w(?![A-Za-z\u0600-\u06FF])', str(week_number), result)

    # Year
    result = result.replace('yyyy', str(jy))
    result = result.replace('YYYY', str(jy))
    result = result.replace('yy', str(jy)[-2:])
    result = result.replace('YY', str(jy)[-2:])

    # Month
    result = result.replace('MMMM', JALALI_MONTHS_LONG[jm - 1])
    result = result.replace('LLLL', JALALI_MONTHS_LONG[jm - 1])
    result = result.replace('MMM', JALALI_MONTHS_LONG[jm - 1])
    result = result.replace('LLL', JALALI_MONTHS_LONG[jm - 1])
    result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])MM(?![A-Za-z\u0600-\u06FF])', f'{jm:02d}', result)
    result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])M(?![A-Za-z\u0600-\u06FF])', str(jm), result)

    # Day
    result = result.replace('dd', f'{jd:02d}')
    result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])d(?![A-Za-z\u0600-\u06FF])', str(jd), result)

    # Quarter
    jq = _jalali_quarter(jm)
    result = result.replace('QQQ', JALALI_SEASONS[jq - 1])
    result = result.replace('QQ', f'{jq:02d}')
    result = re.sub(r'(?<![A-Za-z\u0600-\u06FF0-9])Q(?![A-Za-z\u0600-\u06FF0-9])', str(jq), result)

    # Time tokens
    if dt_obj and hasattr(dt_obj, 'hour'):
        result = result.replace('HH', f'{dt_obj.hour:02d}')
        result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])H(?![A-Za-z\u0600-\u06FF])', str(dt_obj.hour), result)

        hour_12 = dt_obj.hour % 12 or 12
        result = result.replace('hh', f'{hour_12:02d}')
        result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])h(?![A-Za-z\u0600-\u06FF])', str(hour_12), result)

        result = result.replace('mm', f'{dt_obj.minute:02d}')
        result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])m(?![A-Za-z\u0600-\u06FF])', str(dt_obj.minute), result)

        result = result.replace('ss', f'{dt_obj.second:02d}')
        result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])s(?![A-Za-z\u0600-\u06FF])', str(dt_obj.second), result)

        result = re.sub(r'(?<![A-Za-z\u0600-\u06FF])a(?![A-Za-z\u0600-\u06FF])', 'ق.ظ' if dt_obj.hour < 12 else 'ب.ظ', result)

    # Step 3: Restore quoted literals
    for idx, lit_val in enumerate(literals):
        result = result.replace(f"\x00LIT_{idx}\x00", lit_val)

    return result


# ─── Monkey-patch babel.dates.format_date ─────────────────────────────────────

_original_babel_format_date = babel.dates.format_date


def _patched_babel_format_date(date_val, format='medium', locale=babel.dates.LC_TIME, **kwargs):
    """Patched version: returns Jalali-formatted dates for Persian locale."""
    try:
        if _is_persian_locale(locale) and date_val:
            if isinstance(date_val, datetime):
                d = date_val.date()
            elif isinstance(date_val, pydate):
                d = date_val
            else:
                return _original_babel_format_date(date_val, format=format, locale=locale, **kwargs)

            jy, jm, jd = _gregorian_to_jalali(d.year, d.month, d.day)

            if isinstance(format, str) and format not in ('full', 'long', 'medium', 'short'):
                return _format_jalali(format, jy, jm, jd, dt_obj=d)
            elif format == 'short':
                return f"{jy}/{jm:02d}/{jd:02d}"
            elif format == 'full':
                return f"{JALALI_WEEKDAYS[d.weekday()]}، {jd} {JALALI_MONTHS_LONG[jm - 1]} {jy}"
            else:
                return f"{jd} {JALALI_MONTHS_LONG[jm - 1]} {jy}"
    except Exception:
        _logger.debug("Jalali babel format_date fallback", exc_info=True)
    return _original_babel_format_date(date_val, format=format, locale=locale, **kwargs)


# ─── Monkey-patch babel.dates.format_datetime ─────────────────────────────────

_original_babel_format_datetime = babel.dates.format_datetime


def _patched_babel_format_datetime(datetime_val, format='medium', tzinfo=None,
                                    locale=babel.dates.LC_TIME, **kwargs):
    """Patched version: returns Jalali-formatted datetimes for Persian locale with timezone awareness."""
    try:
        if _is_persian_locale(locale) and datetime_val:
            if isinstance(datetime_val, datetime):
                d = datetime_val
            elif isinstance(datetime_val, pydate):
                d = datetime(datetime_val.year, datetime_val.month, datetime_val.day)
            else:
                return _original_babel_format_datetime(
                    datetime_val, format=format, tzinfo=tzinfo, locale=locale, **kwargs)

            # Apply timezone if requested
            if tzinfo:
                target_tz = tzinfo
                if isinstance(target_tz, str):
                    try:
                        target_tz = zoneinfo.ZoneInfo(target_tz)
                    except Exception:
                        pass
                if hasattr(target_tz, 'localize'):
                    if d.tzinfo is None:
                        d = target_tz.localize(d)
                    else:
                        d = d.astimezone(target_tz)
                elif hasattr(target_tz, 'utcoffset'):
                    if d.tzinfo is None:
                        d = d.replace(tzinfo=timezone.utc).astimezone(target_tz)
                    else:
                        d = d.astimezone(target_tz)

            jy, jm, jd = _gregorian_to_jalali(d.year, d.month, d.day)

            if isinstance(format, str) and format not in ('full', 'long', 'medium', 'short'):
                return _format_jalali(format, jy, jm, jd, dt_obj=d)
            elif format == 'short':
                return f"{jy}/{jm:02d}/{jd:02d} {d.hour:02d}:{d.minute:02d}"
            elif format == 'medium':
                return f"{jd} {JALALI_MONTHS_LONG[jm - 1]} {jy}، {d.hour:02d}:{d.minute:02d}"
            elif format == 'long':
                return f"{jd} {JALALI_MONTHS_LONG[jm - 1]} {jy}، {d.hour:02d}:{d.minute:02d}:{d.second:02d}"
            elif format == 'full':
                return f"{JALALI_WEEKDAYS[d.weekday()]}، {jd} {JALALI_MONTHS_LONG[jm - 1]} {jy}، ساعت {d.hour:02d}:{d.minute:02d}:{d.second:02d}"
            else:
                time_str = f"{d.hour:02d}:{d.minute:02d}:{d.second:02d}"
                return f"{jy}/{jm:02d}/{jd:02d} {time_str}"
    except Exception:
        _logger.debug("Jalali babel format_datetime fallback", exc_info=True)
    return _original_babel_format_datetime(
        datetime_val, format=format, tzinfo=tzinfo, locale=locale, **kwargs)


# ─── Monkey-patch odoo.fields.Datetime and odoo.fields.Date ───────────────────
import odoo.fields

_original_fields_to_datetime = odoo.fields.Datetime.to_datetime
_original_fields_to_date = odoo.fields.Date.to_date


def _patched_to_datetime(value):
    """
    Robust server-side parsing for Datetime fields:
    1. Handles datetime and date instances directly.
    2. Gracefully parses strings of varying lengths without slicing errors
       (preventing `ValueError: stray % in format '%Y-%m-%d %H:%M:%'` when len(value) is 18 or partial).
    3. Seamlessly converts Jalali date strings (years 1300..1499) to Gregorian datetime.
    """
    if not value:
        return None
    if isinstance(value, pydate):
        if isinstance(value, datetime):
            if value.tzinfo:
                raise ValueError("Datetime field expects a naive datetime: %s" % value)
            return value
        return datetime.combine(value, datetime.min.time())
    if isinstance(value, str):
        val = value.strip()
        # Check if it looks like a Jalali date string (e.g. '1405-08-23 10:00:00' or '1405/02/08')
        m = re.match(r"^(\d{4})[/-](\d{1,2})[/-](\d{1,2})(?:\s+(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?$", val)
        if m:
            y, mth, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            h = int(m.group(4)) if m.group(4) else 0
            mi = int(m.group(5)) if m.group(5) else 0
            s = int(m.group(6)) if m.group(6) else 0
            if 1300 <= y <= 1499 and 1 <= mth <= 12 and 1 <= d <= 31:
                gy, gm, gd = _raw_jalali_to_gregorian(y, mth, d)
                return datetime(gy, gm, gd, h, mi, s)
        # Flexible format parsing avoiding naive substring slicing
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%Y/%m/%d",
            "%Y-%m",
            "%Y/%m",
            "%Y",
        ):
            try:
                return datetime.strptime(val, fmt)
            except ValueError:
                pass
    return _original_fields_to_datetime(value)


def _patched_to_date(value):
    """
    Robust server-side parsing for Date fields:
    Converts Jalali date strings (years 1300..1499) to Gregorian date,
    and supports standard Gregorian strings.
    """
    if not value:
        return None
    if isinstance(value, pydate):
        if isinstance(value, datetime):
            return value.date()
        return value
    if isinstance(value, str):
        val = value.strip()
        m = re.match(r"^(\d{4})[/-](\d{1,2})[/-](\d{1,2})", val)
        if m:
            y, mth, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if 1300 <= y <= 1499 and 1 <= mth <= 12 and 1 <= d <= 31:
                gy, gm, gd = _raw_jalali_to_gregorian(y, mth, d)
                return pydate(gy, gm, gd)
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
            try:
                return datetime.strptime(val, fmt).date()
            except ValueError:
                pass
    return _original_fields_to_date(value)


# ─── Apply monkey patches at import time ──────────────────────────────────────

babel.dates.format_date = _patched_babel_format_date
babel.dates.format_datetime = _patched_babel_format_datetime

odoo.fields.Datetime.to_datetime = staticmethod(_patched_to_datetime)
odoo.fields.Datetime.from_string = staticmethod(_patched_to_datetime)
odoo.fields.Date.to_date = staticmethod(_patched_to_date)
odoo.fields.Date.from_string = staticmethod(_patched_to_date)

# ─── GroupBy Week formatting for Graph, Pivot, and Analysis views ────────────
try:
    from odoo.addons.web.models.models import Base

    _orig_web_read_group_groupby_formatter = Base._web_read_group_groupby_formatter

    def _web_read_group_groupby_formatter_jalali(self, groupby_spec, values):
        formatter = _orig_web_read_group_groupby_formatter(self, groupby_spec, values)
        granularity = groupby_spec.split(':')[1] if ':' in groupby_spec else None

        company = self.env.company
        if company and getattr(company, 'jalali_calendar_enabled', False) and granularity == 'week':
            digits = getattr(company, 'jalali_calendar_digits', 'persian')
            trans_table = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹') if digits == 'persian' else None

            def jalali_week_formatter(value):
                res, domain = formatter(value)
                if value and isinstance(res, tuple) and len(res) == 2:
                    val_date = value.date() if isinstance(value, datetime) else value
                    jy, jm, jd = _gregorian_to_jalali(val_date.year, val_date.month, val_date.day)
                    day_of_year = jd + ((jm - 1) * 31 if jm <= 6 else 186 + (jm - 7) * 30)
                    farvardin1_g = _raw_jalali_to_gregorian(jy, 1, 1)
                    farvardin1_weekday = (pydate(*farvardin1_g).weekday() + 2) % 7  # Saturday=0
                    j_week = (day_of_year - 1 + farvardin1_weekday) // 7 + 1
                    week_str = f"W{j_week:02d} {jy}"
                    if trans_table:
                        week_str = week_str.translate(trans_table)
                    return (res[0], week_str), domain
                return res, domain

            return jalali_week_formatter

        return formatter

    Base._web_read_group_groupby_formatter = _web_read_group_groupby_formatter_jalali
    _logger.info("OdooLearn General Calendar: patched Base._web_read_group_groupby_formatter for Jalali weeks")
except Exception:
    _logger.warning("Failed to patch Base._web_read_group_groupby_formatter", exc_info=True)


# ─── Excel (.xlsx) and CSV Export Date Conversion ────────────────────────────
try:
    from odoo.addons.web.controllers.export import ExportXlsxWriter, CSVExport
    from odoo.http import request

    _orig_export_write_cell = ExportXlsxWriter.write_cell

    def _write_cell_jalali(self, row, column, cell_value):
        is_jalali = False
        company = None
        try:
            if request and hasattr(request, 'env') and request.env:
                company = request.env.company
                is_jalali = bool(company and getattr(company, 'jalali_calendar_enabled', False))
        except Exception:
            pass

        if is_jalali:
            digits = getattr(company, 'jalali_calendar_digits', 'persian') if company else 'persian'
            trans_table = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹') if digits == 'persian' else None

            if isinstance(cell_value, datetime):
                jy, jm, jd = _gregorian_to_jalali(cell_value.year, cell_value.month, cell_value.day)
                time_str = cell_value.strftime("%H:%M:%S")
                val_str = f"{jy:04d}/{jm:02d}/{jd:02d} {time_str}"
                if trans_table:
                    val_str = val_str.translate(trans_table)
                return self.write(row, column, val_str, self.base_style)
            elif isinstance(cell_value, pydate):
                jy, jm, jd = _gregorian_to_jalali(cell_value.year, cell_value.month, cell_value.day)
                val_str = f"{jy:04d}/{jm:02d}/{jd:02d}"
                if trans_table:
                    val_str = val_str.translate(trans_table)
                return self.write(row, column, val_str, self.base_style)
            elif isinstance(cell_value, str) and re.match(r'^\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}:\d{2})?$', cell_value.strip()):
                val = cell_value.strip()
                parts = val.split(' ')
                ymd = [int(p) for p in parts[0].split('-')]
                if 1900 <= ymd[0] <= 2100 and 1 <= ymd[1] <= 12 and 1 <= ymd[2] <= 31:
                    jy, jm, jd = _gregorian_to_jalali(ymd[0], ymd[1], ymd[2])
                    time_part = f" {parts[1]}" if len(parts) > 1 else ""
                    val_str = f"{jy:04d}/{jm:02d}/{jd:02d}{time_part}"
                    if trans_table:
                        val_str = val_str.translate(trans_table)
                    return self.write(row, column, val_str, self.base_style)

        return _orig_export_write_cell(self, row, column, cell_value)

    ExportXlsxWriter.write_cell = _write_cell_jalali

    _orig_csv_from_data = CSVExport.from_data

    def _csv_from_data_jalali(self, fields, columns_headers, rows):
        is_jalali = False
        company = None
        try:
            if request and hasattr(request, 'env') and request.env:
                company = request.env.company
                is_jalali = bool(company and getattr(company, 'jalali_calendar_enabled', False))
        except Exception:
            pass

        if is_jalali:
            digits = getattr(company, 'jalali_calendar_digits', 'persian') if company else 'persian'
            trans_table = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹') if digits == 'persian' else None
            new_rows = []
            for row in rows:
                new_row = []
                for cell_value in row:
                    if isinstance(cell_value, datetime):
                        jy, jm, jd = _gregorian_to_jalali(cell_value.year, cell_value.month, cell_value.day)
                        time_str = cell_value.strftime("%H:%M:%S")
                        val_str = f"{jy:04d}/{jm:02d}/{jd:02d} {time_str}"
                        cell_value = val_str.translate(trans_table) if trans_table else val_str
                    elif isinstance(cell_value, pydate):
                        jy, jm, jd = _gregorian_to_jalali(cell_value.year, cell_value.month, cell_value.day)
                        val_str = f"{jy:04d}/{jm:02d}/{jd:02d}"
                        cell_value = val_str.translate(trans_table) if trans_table else val_str
                    new_row.append(cell_value)
                new_rows.append(new_row)
            rows = new_rows

        return _orig_csv_from_data(self, fields, columns_headers, rows)

    CSVExport.from_data = _csv_from_data_jalali
    _logger.info("OdooLearn General Calendar: patched ExportXlsxWriter and CSVExport for Jalali dates")
except Exception:
    _logger.warning("Failed to patch Excel / CSV Export", exc_info=True)

_logger.info("OdooLearn General Calendar: babel & fields temporal patched for Jalali with timezone & safe strptime")
