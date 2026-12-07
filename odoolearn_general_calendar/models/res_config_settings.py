# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from .res_company import (
    _compare_month_day,
    _gregorian_to_jalali,
    _is_persian_env,
    _jalali_month_length,
    _patch_fiscal_month_selection,
)


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    jalali_calendar_enabled = fields.Boolean(
        related='company_id.jalali_calendar_enabled',
        readonly=False,
        string='فعال‌سازی تقویم و سال مالی شمسی',
    )
    jalali_calendar_digits = fields.Selection(
        related='company_id.jalali_calendar_digits',
        readonly=False,
        string='نوع نمایش ارقام تقویم',
    )
    jalali_show_gregorian_secondary = fields.Boolean(
        related='company_id.jalali_show_gregorian_secondary',
        readonly=False,
        string='نمایش تاریخ میلادی متناظر',
    )

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        res = super().fields_get(allfields=allfields, attributes=attributes)
        company = self.env.company
        if company and getattr(company, 'jalali_calendar_enabled', False) and _is_persian_env(self.env):
            _patch_fiscal_month_selection(res)
        return res

    @api.constrains('fiscalyear_last_day', 'fiscalyear_last_month')
    def _check_fiscalyear(self):
        for wiz in self:
            if not wiz.company_id.jalali_calendar_enabled:
                try:
                    super(ResConfigSettings, wiz)._check_fiscalyear()
                except AttributeError:
                    pass
                continue

            fiscal_month = int(wiz.fiscalyear_last_month or 12)
            fiscal_month = min(max(fiscal_month, 1), 12)
            fiscal_day = int(wiz.fiscalyear_last_day or 1)
            if fiscal_day <= 0:
                raise ValidationError(_("Invalid fiscal year last day"))

            if fiscal_month == 12 and fiscal_day in (29, 30):
                continue

            today = fields.Date.context_today(wiz)
            jy, _jalali_month, _jalali_day = _gregorian_to_jalali(
                today.year, today.month, today.day
            )
            max_day = _jalali_month_length(jy, fiscal_month)
            if fiscal_day > max_day:
                raise ValidationError(
                    _('Incorrect fiscal year date: day is out of range for month. Month: %(month)s; Day: %(day)s',
                      month=wiz.fiscalyear_last_month, day=wiz.fiscalyear_last_day),
                )
