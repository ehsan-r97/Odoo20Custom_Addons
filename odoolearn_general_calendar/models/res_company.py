from datetime import date as pydate, timedelta, datetime

from odoo import _, models, api, fields
from odoo.exceptions import ValidationError

JALALI_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد",
    "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر",
    "دی", "بهمن", "اسفند",
]

JALALI_MONTH_SELECTION = [
    ('1', 'فروردین'),
    ('2', 'اردیبهشت'),
    ('3', 'خرداد'),
    ('4', 'تیر'),
    ('5', 'مرداد'),
    ('6', 'شهریور'),
    ('7', 'مهر'),
    ('8', 'آبان'),
    ('9', 'آذر'),
    ('10', 'دی'),
    ('11', 'بهمن'),
    ('12', 'اسفند'),
]


def _gregorian_to_jalali(gy, gm, gd):
    """Pure-python Gregorian → Jalali conversion."""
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


def _is_persian_env(env):
    """Check if the current user's interface language is Persian."""
    lang = (env.context.get('lang') or env.user.lang or '').lower()
    return lang.startswith('fa')


def _is_gregorian_leap_year(gy: int) -> bool:
    return (gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)


def _raw_jalali_to_gregorian(jy: int, jm: int, jd: int):
    """Raw arithmetic Jalali → Gregorian conversion."""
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
    sal_a = [0, 31, 29 if _is_gregorian_leap_year(gy) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    while gm <= 12 and gd > sal_a[gm]:
        gd -= sal_a[gm]
        gm += 1

    return gy, gm, gd


def _jalali_is_leap_year(jy: int) -> bool:
    """Determine if a Jalali year is leap by comparing year lengths."""
    g1 = _raw_jalali_to_gregorian(jy, 1, 1)
    g2 = _raw_jalali_to_gregorian(jy + 1, 1, 1)
    return (pydate(*g2) - pydate(*g1)).days == 366


def _jalali_month_length(jy: int, jm: int) -> int:
    if jm <= 6:
        return 31
    if jm <= 11:
        return 30
    return 30 if _jalali_is_leap_year(jy) else 29


def _is_valid_jalali_date(jy: int, jm: int, jd: int) -> bool:
    if not (1200 <= jy <= 1699):
        return False
    if not (1 <= jm <= 12):
        return False
    max_d = _jalali_month_length(jy, jm)
    return 1 <= jd <= max_d


def _jalali_to_gregorian(jy: int, jm: int, jd: int):
    """Jalali → Gregorian conversion with strict validation."""
    if not _is_valid_jalali_date(jy, jm, jd):
        raise ValueError(f"Invalid Jalali date: {jy}/{jm}/{jd}")
    return _raw_jalali_to_gregorian(jy, jm, jd)


def _compare_month_day(m1: int, d1: int, m2: int, d2: int) -> int:
    """Return -1/0/1 for (m1,d1) compared to (m2,d2)."""
    if m1 != m2:
        return -1 if m1 < m2 else 1
    if d1 != d2:
        return -1 if d1 < d2 else 1
    return 0


def _patch_fiscal_month_selection(res):
    """Replace fiscal year month selection with Jalali names if present."""
    if 'fiscalyear_last_month' in res:
        field_info = res['fiscalyear_last_month']
        if 'selection' in field_info:
            field_info['selection'] = JALALI_MONTH_SELECTION
    return res


class ResCompany(models.Model):
    _inherit = 'res.company'

    jalali_calendar_enabled = fields.Boolean(
        string='فعال‌سازی تقویم و سال مالی شمسی',
        default=True,
        help='اگر فعال باشد، سال مالی و شماره‌گذاری اسناد مالی این شرکت بر اساس تقویم شمسی محاسبه می‌شوند، حتی اگر کاربر با زبان دیگری کار کند.',
    )
    jalali_calendar_digits = fields.Selection([
        ('persian', 'اعداد فارسی'),
        ('english', 'اعداد انگلیسی'),
    ], string='نوع نمایش ارقام تقویم', default='persian')
    jalali_show_gregorian_secondary = fields.Boolean(
        string='نمایش تاریخ میلادی متناظر',
        default=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            is_jalali = vals.get('jalali_calendar_enabled', True)
            if is_jalali:
                if 'fiscalyear_last_month' not in vals:
                    vals['fiscalyear_last_month'] = '12'
                last_m = int(vals.get('fiscalyear_last_month', 12))
                # Only if the month is Esfand (month 12) does 31 not exist and needs defaulting to 29
                if 'fiscalyear_last_day' not in vals:
                    vals['fiscalyear_last_day'] = 29 if last_m == 12 else min(31, _jalali_month_length(1404, last_m))
                elif last_m == 12 and vals.get('fiscalyear_last_day') == 31:
                    vals['fiscalyear_last_day'] = 29
        return super().create(vals_list)

    @api.model
    def get_jalali_calendar_config(self):
        """Return company-level Jalali calendar settings for the active company."""
        company = self.env.company
        return {
            'digits': company.jalali_calendar_digits or 'persian',
            'show_gregorian': bool(company.jalali_show_gregorian_secondary),
            'enabled': bool(company.jalali_calendar_enabled),
        }

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        res = super().fields_get(allfields=allfields, attributes=attributes)
        company = self.env.company
        if company and getattr(company, 'jalali_calendar_enabled', False) and _is_persian_env(self.env):
            _patch_fiscal_month_selection(res)
        return res

    def compute_fiscalyear_dates(self, current_date):
        """Compute the fiscal year start and end dates.

        Decoupled from user language: uses company.jalali_calendar_enabled.
        All accounting calculations remain consistent across all users.
        """
        if not self.jalali_calendar_enabled:
            return super().compute_fiscalyear_dates(current_date)

        current_date = fields.Date.to_date(current_date)
        if not current_date:
            current_date = fields.Date.context_today(self)

        # Check for explicitly configured account.fiscal.year records first
        if 'account.fiscal.year' in self.env:
            fiscalyear = self.env['account.fiscal.year'].search([
                ('company_id', '=', self.id),
                ('date_from', '<=', current_date),
                ('date_to', '>=', current_date),
            ], limit=1)
            if fiscalyear:
                return {
                    'date_from': fiscalyear.date_from,
                    'date_to': fiscalyear.date_to,
                    'record': fiscalyear,
                }

        jy, jm, jd = _gregorian_to_jalali(current_date.year, current_date.month, current_date.day)

        fiscal_month = int(self.fiscalyear_last_month or 12)
        fiscal_month = min(max(fiscal_month, 1), 12)
        fiscal_day = int(self.fiscalyear_last_day or 1)
        fiscal_day = max(fiscal_day, 1)

        # Standard Iranian fiscal year (Esfand 29/30 or Gregorian 20 March): treat as full Esfand
        if (fiscal_month == 12 and fiscal_day >= 29) or (fiscal_month == 3 and fiscal_day in (19, 20, 21)):
            fiscal_month = 12
            fiscal_day = 29

        # For Esfand ending (day >= 29), treat as the full last day of Esfand for that year
        actual_end_day_current = (
            _jalali_month_length(jy, 12)
            if (fiscal_month == 12 and fiscal_day >= 29)
            else min(fiscal_day, _jalali_month_length(jy, fiscal_month))
        )
        end_jy = jy if _compare_month_day(jm, jd, fiscal_month, actual_end_day_current) <= 0 else jy + 1

        if fiscal_month == 12 and fiscal_day >= 29:
            end_day = _jalali_month_length(end_jy, 12)
            prev_end_day = _jalali_month_length(end_jy - 1, 12)
        else:
            end_day = min(fiscal_day, _jalali_month_length(end_jy, fiscal_month))
            prev_end_day = min(fiscal_day, _jalali_month_length(end_jy - 1, fiscal_month))

        date_to_g = pydate(*_raw_jalali_to_gregorian(end_jy, fiscal_month, end_day))
        prev_end_g = pydate(*_raw_jalali_to_gregorian(end_jy - 1, fiscal_month, prev_end_day))
        date_from_g = prev_end_g + timedelta(days=1)
        start_jy, _, _ = _gregorian_to_jalali(date_from_g.year, date_from_g.month, date_from_g.day)
        end_label_jy, _, _ = _gregorian_to_jalali(date_to_g.year, date_to_g.month, date_to_g.day)

        return {
            'date_from': date_from_g,
            'date_to': date_to_g,
            'start_year': start_jy,
            'end_year': end_label_jy,
        }

    @api.constrains('account_opening_move_id', 'fiscalyear_last_day', 'fiscalyear_last_month')
    def _check_fiscalyear_last_day(self):
        """Validate fiscal year end day/month based on company calendar setting.

        Safely handles multi-record company recordsets without Expected Singleton errors.
        """
        for rec in self:
            if not rec.jalali_calendar_enabled:
                try:
                    super(ResCompany, rec)._check_fiscalyear_last_day()
                except AttributeError:
                    pass
                continue

            fiscal_month = int(rec.fiscalyear_last_month or 12)
            fiscal_month = min(max(fiscal_month, 1), 12)
            fiscal_day = int(rec.fiscalyear_last_day or 1)
            if fiscal_day <= 0:
                raise ValidationError(_("Invalid fiscal year last day"))

            if fiscal_month == 12 and fiscal_day in (29, 30):
                continue

            if rec.account_opening_date:
                jy, _jalali_month, _jalali_day = _gregorian_to_jalali(
                    rec.account_opening_date.year,
                    rec.account_opening_date.month,
                    rec.account_opening_date.day,
                )
            else:
                today = datetime.now().date()
                jy, _jalali_month, _jalali_day = _gregorian_to_jalali(
                    today.year, today.month, today.day
                )

            max_day = _jalali_month_length(jy, fiscal_month)
            if fiscal_day > max_day:
                raise ValidationError(_("Invalid fiscal year last day"))



class AccountFinancialYearOp(models.TransientModel):
    _inherit = 'account.financial.year.op'

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        res = super().fields_get(allfields=allfields, attributes=attributes)
        if _is_persian_env(self.env):
            _patch_fiscal_month_selection(res)
        return res
