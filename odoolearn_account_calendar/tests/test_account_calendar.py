from odoo.tests import TransactionCase, tagged
from odoo import fields
from datetime import date as pydate
from odoo.addons.odoolearn_general_calendar.models.res_company import (
    _gregorian_to_jalali,
    _jalali_to_gregorian,
    _jalali_month_length,
)


@tagged("post_install", "-at_install")
class TestAccountCalendarReport(TransactionCase):

    def test_account_report_jalali_bounds(self):
        env_fa = self.env(context={"lang": "fa_IR"})
        report = env_fa["account.report"].search([("filter_date_range", "=", True)], limit=1)
        self.assertTrue(report, "Account report with date range must be found")

        options = report.get_options({"date": {"period_type": "month"}})
        d_month = options.get("date", {})
        self.assertTrue(d_month.get("date_from"))
        self.assertTrue(d_month.get("date_to"))

        today = fields.Date.today()
        jy, jm, jd = _gregorian_to_jalali(today.year, today.month, today.day)
        expected_g_start = pydate(*_jalali_to_gregorian(jy, jm, 1))
        expected_g_end = pydate(*_jalali_to_gregorian(jy, jm, _jalali_month_length(jy, jm)))
        self.assertEqual(fields.Date.to_date(d_month["date_from"]), expected_g_start)
        self.assertEqual(fields.Date.to_date(d_month["date_to"]), expected_g_end)

    def test_account_report_quarter_bounds(self):
        env_fa = self.env(context={"lang": "fa_IR"})
        report = env_fa["account.report"].search([("filter_date_range", "=", True)], limit=1)
        options = report.get_options({"date": {"period_type": "quarter"}})
        d_quarter = options.get("date", {})
        self.assertTrue(d_quarter.get("date_from"))
        self.assertTrue(d_quarter.get("date_to"))

        today = fields.Date.today()
        jy, jm, _ = _gregorian_to_jalali(today.year, today.month, today.day)
        q_start_month = ((jm - 1) // 3) * 3 + 1
        q_end_month = q_start_month + 2
        expected_start = pydate(*_jalali_to_gregorian(jy, q_start_month, 1))
        expected_end = pydate(*_jalali_to_gregorian(jy, q_end_month, _jalali_month_length(jy, q_end_month)))
        self.assertEqual(fields.Date.to_date(d_quarter["date_from"]), expected_start)
        self.assertEqual(fields.Date.to_date(d_quarter["date_to"]), expected_end)

    def test_bank_statement_line_default_date(self):
        env_fa = self.env(context={"lang": "fa_IR"})
        defaults = env_fa["account.bank.statement.line"].default_get(["date"])
        self.assertEqual(defaults.get("date"), fields.Date.context_today(env_fa["account.bank.statement.line"]))

    def test_account_report_jalali_date_labels(self):
        """Test _build_date_label produces Jalali year and date strings."""
        env_fa = self.env(context={"lang": "fa_IR"})
        Report = env_fa["account.report"]
        opts = {'filter_date': {'range_mode': True, 'filters': {}}}
        # Full year 1405
        label_year = Report._build_date_label(opts, True, pydate(2026, 3, 21), pydate(2027, 3, 20))
        self.assertIn('۱۴۰۵', label_year)
        # Single date
        label_single = Report._build_date_label(opts, False, None, pydate(2026, 11, 15))
        self.assertIn('۱۴۰۵', label_single)
        # Shahrivar 1405
        label_month = Report._build_date_label(opts, True, pydate(2026, 8, 23), pydate(2026, 9, 22))
        self.assertIn('شهریور', label_month)
        self.assertIn('۱۴۰۵', label_month)

