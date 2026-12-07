# -*- coding: utf-8 -*-
# Part of OdooLearn (https://odoolearn.ir). See LICENSE file for full copyright and licensing details.

from datetime import date as pydate
from odoo.tests import TransactionCase, tagged
from odoo import fields
from odoo.addons.odoolearn_general_calendar.models.res_company import (
    _gregorian_to_jalali,
    _jalali_to_gregorian,
    _jalali_month_length,
    JALALI_MONTHS,
)


@tagged("post_install", "-at_install")
class TestPayrollCalendar(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.write({
            'jalali_calendar_enabled': True,
            'jalali_calendar_digits': 'persian',
        })

    def test_payslip_default_dates_jalali(self):
        env_fa = self.env(context={"lang": "fa_IR"})
        defaults = env_fa["hr.payslip"].default_get(["date_from", "date_to"])

        today = fields.Date.today()
        jy, jm, jd = _gregorian_to_jalali(today.year, today.month, today.day)
        expected_start = pydate(*_jalali_to_gregorian(jy, jm, 1))
        expected_end = pydate(*_jalali_to_gregorian(jy, jm, _jalali_month_length(jy, jm)))

        self.assertEqual(defaults.get("date_from"), expected_start, "date_from must default to 1st of Jalali month")
        self.assertEqual(defaults.get("date_to"), expected_end, "date_to must default to last day of Jalali month")

    def test_payslip_schedule_timedelta(self):
        env_fa = self.env(context={"lang": "fa_IR"})
        payslip_model = env_fa["hr.payslip"]

        # Farvardin 1st (31 days)
        g_farvardin_1 = pydate(*_jalali_to_gregorian(1405, 1, 1))
        delta = payslip_model._schedule_timedelta("monthly", g_farvardin_1)
        end_date = g_farvardin_1 + delta
        jy, jm, jd = _gregorian_to_jalali(end_date.year, end_date.month, end_date.day)
        self.assertEqual((jy, jm, jd), (1405, 1, 31), "Farvardin must end on day 31")

        # Mehr 1st (30 days)
        g_mehr_1 = pydate(*_jalali_to_gregorian(1405, 7, 1))
        delta_mehr = payslip_model._schedule_timedelta("monthly", g_mehr_1)
        end_mehr = g_mehr_1 + delta_mehr
        jy, jm, jd = _gregorian_to_jalali(end_mehr.year, end_mehr.month, end_mehr.day)
        self.assertEqual((jy, jm, jd), (1405, 7, 30), "Mehr must end on day 30")

        # Esfand 1404 (normal year 29 days)
        g_esfand_1404 = pydate(*_jalali_to_gregorian(1404, 12, 1))
        delta_esfand = payslip_model._schedule_timedelta("monthly", g_esfand_1404)
        end_esfand = g_esfand_1404 + delta_esfand
        jy, jm, jd = _gregorian_to_jalali(end_esfand.year, end_esfand.month, end_esfand.day)
        self.assertEqual((jy, jm, jd), (1404, 12, 29), "Esfand 1404 must end on day 29")

        # Esfand 1403 (leap year 30 days)
        g_esfand_1403 = pydate(*_jalali_to_gregorian(1403, 12, 1))
        delta_esfand_leap = payslip_model._schedule_timedelta("monthly", g_esfand_1403)
        end_esfand_leap = g_esfand_1403 + delta_esfand_leap
        jy, jm, jd = _gregorian_to_jalali(end_esfand_leap.year, end_esfand_leap.month, end_esfand_leap.day)
        self.assertEqual((jy, jm, jd), (1403, 12, 30), "Esfand 1403 (leap) must end on day 30")

    def test_payslip_run_defaults_and_naming(self):
        env_fa = self.env(context={"lang": "fa_IR"})
        run_model = env_fa["hr.payslip.run"]
        defaults = run_model.default_get(["date_start", "date_end"])

        today = fields.Date.today()
        jy, jm, jd = _gregorian_to_jalali(today.year, today.month, today.day)
        expected_start = pydate(*_jalali_to_gregorian(jy, jm, 1))
        expected_end = pydate(*_jalali_to_gregorian(jy, jm, _jalali_month_length(jy, jm)))

        self.assertEqual(defaults.get("date_start"), expected_start)
        self.assertEqual(defaults.get("date_end"), expected_end)

        # Test Persian batch name
        batch_name = run_model._get_name_for_period({"date_start": expected_start, "date_end": expected_end})
        self.assertIn(JALALI_MONTHS[jm - 1], batch_name, "Batch name must include Persian month name")
