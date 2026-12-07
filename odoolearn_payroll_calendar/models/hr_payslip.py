# -*- coding: utf-8 -*-
# Part of OdooLearn (https://odoolearn.ir). See LICENSE file for full copyright and licensing details.

from datetime import date as pydate, timedelta, datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.addons.odoolearn_general_calendar.models.res_company import (
    JALALI_MONTHS,
    _gregorian_to_jalali,
    _is_persian_env,
    _jalali_month_length,
    _jalali_to_gregorian,
)


def _to_persian_digits(s, active=True):
    if not active:
        return str(s)
    p_digits = '۰۱۲۳۴۵۶۷۸۹'
    return ''.join(p_digits[int(c)] if c.isdigit() else c for c in str(s))


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    jalali_date_from = fields.Char(
        string="تاریخ شروع (شمسی)",
        compute="_compute_jalali_dates",
        store=True,
        help="تاریخ شروع دوره فیش حقوقی به تقویم خورشیدی",
    )
    jalali_date_to = fields.Char(
        string="تاریخ پایان (شمسی)",
        compute="_compute_jalali_dates",
        store=True,
        help="تاریخ پایان دوره فیش حقوقی به تقویم خورشیدی",
    )
    jalali_period = fields.Char(
        string="دوره حقوقی (شمسی)",
        compute="_compute_jalali_dates",
        store=True,
        help="عنوان دوره ماهانه یا فصلی فیش به تقویم خورشیدی",
    )

    def _is_jalali_payroll_active(self):
        company = self.company_id or self.env.company
        return bool(company and getattr(company, "jalali_calendar_enabled", False) and _is_persian_env(self.env))

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        company = self.env.company
        if company and getattr(company, "jalali_calendar_enabled", False) and _is_persian_env(self.env):
            today = pydate.today()
            jy, jm, jd = _gregorian_to_jalali(today.year, today.month, today.day)
            if 'date_from' in fields_list and not self.env.context.get('default_date_from'):
                res['date_from'] = pydate(*_jalali_to_gregorian(jy, jm, 1))
            if 'date_to' in fields_list and not self.env.context.get('default_date_to'):
                res['date_to'] = pydate(*_jalali_to_gregorian(jy, jm, _jalali_month_length(jy, jm)))
        return res

    def _schedule_period_start(self, schedule, today, country_code=False):
        if not self._is_jalali_payroll_active():
            return super()._schedule_period_start(schedule, today, country_code=country_code)

        jy, jm, jd = _gregorian_to_jalali(today.year, today.month, today.day)

        if schedule == 'quarterly':
            q_start_m = ((jm - 1) // 3) * 3 + 1
            return pydate(*_jalali_to_gregorian(jy, q_start_m, 1))
        elif schedule == 'semi-annually':
            semi_start_m = 7 if jm > 6 else 1
            return pydate(*_jalali_to_gregorian(jy, semi_start_m, 1))
        elif schedule == 'annually':
            return pydate(*_jalali_to_gregorian(jy, 1, 1))
        elif schedule == 'weekly':
            # Saturday is the first day of the week in Iran
            days_since_sat = (today.weekday() + 2) % 7
            return today - timedelta(days=days_since_sat)
        elif schedule == 'bi-weekly':
            days_since_sat = (today.weekday() + 2) % 7
            return today - timedelta(days=days_since_sat)
        elif schedule == 'semi-monthly':
            start_jd = 1 if jd < 16 else 16
            return pydate(*_jalali_to_gregorian(jy, jm, start_jd))
        elif schedule == 'bi-monthly':
            bm_start = ((jm - 1) // 2) * 2 + 1
            return pydate(*_jalali_to_gregorian(jy, bm_start, 1))
        elif schedule == 'daily':
            return today
        else:  # monthly (default)
            return pydate(*_jalali_to_gregorian(jy, jm, 1))

    def _schedule_timedelta(self, schedule, date_from, country_code=False):
        if not self._is_jalali_payroll_active():
            return super()._schedule_timedelta(schedule, date_from, country_code=country_code)

        if not date_from:
            return relativedelta(days=0)

        jy, jm, jd = _gregorian_to_jalali(date_from.year, date_from.month, date_from.day)

        if schedule == 'quarterly':
            q_end_m = ((jm - 1) // 3 + 1) * 3
            end_jd = _jalali_month_length(jy, q_end_m)
            end_date = pydate(*_jalali_to_gregorian(jy, q_end_m, end_jd))
            return relativedelta(days=(end_date - date_from).days)
        elif schedule == 'semi-annually':
            end_jm = 6 if jm <= 6 else 12
            end_jd = _jalali_month_length(jy, end_jm)
            end_date = pydate(*_jalali_to_gregorian(jy, end_jm, end_jd))
            return relativedelta(days=(end_date - date_from).days)
        elif schedule == 'annually':
            end_jd = _jalali_month_length(jy, 12)
            end_date = pydate(*_jalali_to_gregorian(jy, 12, end_jd))
            return relativedelta(days=(end_date - date_from).days)
        elif schedule == 'weekly':
            return relativedelta(days=6)
        elif schedule == 'bi-weekly':
            return relativedelta(days=13)
        elif schedule == 'semi-monthly':
            end_jd = 15 if jd < 16 else _jalali_month_length(jy, jm)
            end_date = pydate(*_jalali_to_gregorian(jy, jm, end_jd))
            return relativedelta(days=(end_date - date_from).days)
        elif schedule == 'bi-monthly':
            bm_end = min(12, ((jm - 1) // 2 + 1) * 2)
            end_jd = _jalali_month_length(jy, bm_end)
            end_date = pydate(*_jalali_to_gregorian(jy, bm_end, end_jd))
            return relativedelta(days=(end_date - date_from).days)
        elif schedule == 'daily':
            return relativedelta(days=0)
        else:  # monthly (default)
            end_jd = _jalali_month_length(jy, jm)
            end_date = pydate(*_jalali_to_gregorian(jy, jm, end_jd))
            return relativedelta(days=(end_date - date_from).days)

    def _get_period_name(self, cache):
        if not self._is_jalali_payroll_active():
            return super()._get_period_name(cache)

        self.ensure_one()
        if not self.date_from or not self.date_to:
            return ""

        jy_s, jm_s, jd_s = _gregorian_to_jalali(self.date_from.year, self.date_from.month, self.date_from.day)
        jy_e, jm_e, jd_e = _gregorian_to_jalali(self.date_to.year, self.date_to.month, self.date_to.day)

        company = self.company_id or self.env.company
        use_persian_digits = getattr(company, 'jalali_calendar_digits', 'persian') == 'persian'

        schedule = (hasattr(self, 'version_id') and self.version_id and self.version_id.schedule_pay) or \
                   (hasattr(self, 'struct_id') and self.struct_id and self.struct_id.type_id and self.struct_id.type_id.default_schedule_pay) or 'monthly'

        if schedule == 'monthly' and jy_s == jy_e and jm_s == jm_e:
            month_name = JALALI_MONTHS[jm_s - 1]
            return f"{month_name} {_to_persian_digits(jy_s, use_persian_digits)}"
        elif schedule == 'quarterly' and jy_s == jy_e:
            q_num = (jm_s - 1) // 3 + 1
            q_names = {1: 'اول', 2: 'دوم', 3: 'سوم', 4: 'چهارم'}
            return f"سه ماهه {q_names.get(q_num, _to_persian_digits(q_num, use_persian_digits))} {_to_persian_digits(jy_s, use_persian_digits)}"
        elif schedule == 'annually' and jy_s == jy_e:
            return f"سال {_to_persian_digits(jy_s, use_persian_digits)}"
        else:
            if jy_s == jy_e and jm_s == jm_e:
                return f"{_to_persian_digits(jd_s, use_persian_digits)} تا {_to_persian_digits(jd_e, use_persian_digits)} {JALALI_MONTHS[jm_s - 1]} {_to_persian_digits(jy_s, use_persian_digits)}"
            elif jy_s == jy_e:
                return f"{_to_persian_digits(jd_s, use_persian_digits)} {JALALI_MONTHS[jm_s - 1]} تا {_to_persian_digits(jd_e, use_persian_digits)} {JALALI_MONTHS[jm_e - 1]} {_to_persian_digits(jy_s, use_persian_digits)}"
            else:
                return f"{_to_persian_digits(jd_s, use_persian_digits)} {JALALI_MONTHS[jm_s - 1]} {_to_persian_digits(jy_s, use_persian_digits)} تا {_to_persian_digits(jd_e, use_persian_digits)} {JALALI_MONTHS[jm_e - 1]} {_to_persian_digits(jy_e, use_persian_digits)}"

    @api.depends('employee_id', 'date_from', 'date_to', 'struct_id')
    def _compute_name(self):
        super()._compute_name()
        for slip in self:
            if slip._is_jalali_payroll_active() and slip.employee_id and slip.date_from and slip.date_to:
                period_str = slip._get_period_name({})
                emp_name = slip.employee_id.name or slip.employee_id.legal_name or ''
                slip.name = f"فیش حقوقی - {emp_name} - {period_str}"

    @api.depends('date_from', 'date_to')
    def _compute_jalali_dates(self):
        for slip in self:
            company = slip.company_id or self.env.company
            use_persian_digits = getattr(company, 'jalali_calendar_digits', 'persian') == 'persian'

            if slip.date_from:
                jy, jm, jd = _gregorian_to_jalali(slip.date_from.year, slip.date_from.month, slip.date_from.day)
                formatted_d = f"{jy:04d}/{jm:02d}/{jd:02d}"
                slip.jalali_date_from = _to_persian_digits(formatted_d, use_persian_digits)
            else:
                slip.jalali_date_from = False

            if slip.date_to:
                jy, jm, jd = _gregorian_to_jalali(slip.date_to.year, slip.date_to.month, slip.date_to.day)
                formatted_d = f"{jy:04d}/{jm:02d}/{jd:02d}"
                slip.jalali_date_to = _to_persian_digits(formatted_d, use_persian_digits)
            else:
                slip.jalali_date_to = False

            if slip.date_from and slip.date_to and slip._is_jalali_payroll_active():
                slip.jalali_period = slip._get_period_name({})
            else:
                slip.jalali_period = False
