# -*- coding: utf-8 -*-
# Part of OdooLearn (https://odoolearn.ir). See LICENSE file for full copyright and licensing details.

from datetime import date as pydate, datetime
from odoo import api, fields, models, _
from odoo.addons.odoolearn_general_calendar.models.res_company import (
    JALALI_MONTHS,
    _gregorian_to_jalali,
    _is_persian_env,
    _jalali_month_length,
    _jalali_to_gregorian,
)
from .hr_payslip import _to_persian_digits


class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    jalali_date_start = fields.Char(
        string="تاریخ شروع (شمسی)",
        compute="_compute_jalali_dates",
        store=True,
        help="تاریخ شروع بسته حقوق و دستمزد به گاهشمار خورشیدی",
    )
    jalali_date_end = fields.Char(
        string="تاریخ پایان (شمسی)",
        compute="_compute_jalali_dates",
        store=True,
        help="تاریخ پایان بسته حقوق و دستمزد به گاهشمار خورشیدی",
    )
    jalali_period = fields.Char(
        string="دوره حقوقی (شمسی)",
        compute="_compute_jalali_dates",
        store=True,
        help="عنوان دوره ماهانه یا فصلی بسته به تقویم خورشیدی",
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
            if 'date_start' in fields_list and not self.env.context.get('default_date_start'):
                res['date_start'] = pydate(*_jalali_to_gregorian(jy, jm, 1))
            if 'date_end' in fields_list and not self.env.context.get('default_date_end'):
                res['date_end'] = pydate(*_jalali_to_gregorian(jy, jm, _jalali_month_length(jy, jm)))
        return res

    def _get_name_for_period(self, vals=None, cache=None):
        if not self._is_jalali_payroll_active():
            return super()._get_name_for_period(vals=vals, cache=cache)

        vals = vals or {}
        date_start = vals.get('date_start') or self.date_start
        date_end = vals.get('date_end') or self.date_end
        if not date_start or not date_end:
            return ""

        if isinstance(date_start, str):
            date_start = pydate.fromisoformat(date_start)
        elif isinstance(date_start, datetime):
            date_start = date_start.date()

        if isinstance(date_end, str):
            date_end = pydate.fromisoformat(date_end)
        elif isinstance(date_end, datetime):
            date_end = date_end.date()

        jy_s, jm_s, jd_s = _gregorian_to_jalali(date_start.year, date_start.month, date_start.day)
        jy_e, jm_e, jd_e = _gregorian_to_jalali(date_end.year, date_end.month, date_end.day)

        company = self.company_id or self.env.company
        use_persian_digits = getattr(company, 'jalali_calendar_digits', 'persian') == 'persian'

        if jy_s == jy_e and jm_s == 1 and jd_s == 1 and jm_e == 12 and jd_e == _jalali_month_length(jy_e, 12):
            name = f"حقوق و دستمزد سال {_to_persian_digits(jy_s, use_persian_digits)}"
        elif jy_s == jy_e and jm_s == jm_e:
            name = f"حقوق و دستمزد {JALALI_MONTHS[jm_s - 1]} {_to_persian_digits(jy_s, use_persian_digits)}"
        elif jy_s == jy_e:
            name = f"حقوق و دستمزد {JALALI_MONTHS[jm_s - 1]} تا {JALALI_MONTHS[jm_e - 1]} {_to_persian_digits(jy_s, use_persian_digits)}"
        else:
            name = f"حقوق و دستمزد {JALALI_MONTHS[jm_s - 1]} {_to_persian_digits(jy_s, use_persian_digits)} تا {JALALI_MONTHS[jm_e - 1]} {_to_persian_digits(jy_e, use_persian_digits)}"

        struct_id = vals.get('structure_id') or (self.structure_id and self.structure_id.id)
        if struct_id:
            structure = self.env['hr.payroll.structure'].browse(struct_id)
            if structure.country_code:
                name += f" ({structure.country_code})"
        return name

    @api.depends('date_start', 'date_end')
    def _compute_jalali_dates(self):
        for run in self:
            company = run.company_id or self.env.company
            use_persian_digits = getattr(company, 'jalali_calendar_digits', 'persian') == 'persian'

            if run.date_start:
                jy, jm, jd = _gregorian_to_jalali(run.date_start.year, run.date_start.month, run.date_start.day)
                formatted_d = f"{jy:04d}/{jm:02d}/{jd:02d}"
                run.jalali_date_start = _to_persian_digits(formatted_d, use_persian_digits)
            else:
                run.jalali_date_start = False

            if run.date_end:
                jy, jm, jd = _gregorian_to_jalali(run.date_end.year, run.date_end.month, run.date_end.day)
                formatted_d = f"{jy:04d}/{jm:02d}/{jd:02d}"
                run.jalali_date_end = _to_persian_digits(formatted_d, use_persian_digits)
            else:
                run.jalali_date_end = False

            if run.date_start and run.date_end and run._is_jalali_payroll_active():
                run.jalali_period = run._get_name_for_period()
            else:
                run.jalali_period = False
