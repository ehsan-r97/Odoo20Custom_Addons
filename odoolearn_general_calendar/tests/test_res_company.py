from datetime import date
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPersianFiscalYearConstraints(TransactionCase):

    def test_company_creation_uses_valid_jalali_fiscal_defaults(self):
        company = self.env['res.company'].with_context(lang='fa_IR').create({
            'name': 'Persian Calendar Test Company',
            'jalali_calendar_enabled': True,
        })
        self.assertEqual(company.fiscalyear_last_month, '12')
        self.assertEqual(company.fiscalyear_last_day, 29)

    def test_company_creation_in_english_defaults_jalali_fiscal_year(self):
        """P2-01: Company created in English environment with implicit jalali_calendar_enabled=True."""
        company = self.env['res.company'].with_context(lang='en_US').create({
            'name': 'English Context Jalali Company',
        })
        self.assertTrue(company.jalali_calendar_enabled)
        self.assertEqual(company.fiscalyear_last_month, '12')
        self.assertEqual(company.fiscalyear_last_day, 29)

    def test_company_creation_with_jalali_disabled(self):
        """P2-01: Explicitly disabling Jalali allows standard Gregorian defaults."""
        company = self.env['res.company'].with_context(lang='en_US').create({
            'name': 'Disabled Jalali Company',
            'jalali_calendar_enabled': False,
            'fiscalyear_last_month': '12',
            'fiscalyear_last_day': 31,
        })
        self.assertFalse(company.jalali_calendar_enabled)
        self.assertEqual(company.fiscalyear_last_day, 31)

    def test_multi_company_validation_no_singleton_error(self):
        """P2-02: Ensure _check_fiscalyear_last_day works on a multi-company recordset."""
        comp1 = self.env['res.company'].create({'name': 'Multi Comp 1'})
        comp2 = self.env['res.company'].create({'name': 'Multi Comp 2'})
        multi_companies = comp1 | comp2
        # Calling validation on recordset of length 2 must not raise Expected Singleton
        multi_companies._check_fiscalyear_last_day()

    def test_invalid_company_fiscal_day_raises_validation_error(self):
        company = self.env.company.with_context(lang='fa_IR')
        company.jalali_calendar_enabled = True
        with self.assertRaises(ValidationError):
            company.write({
                'fiscalyear_last_month': '12',
                'fiscalyear_last_day': 31,
            })

    def test_invalid_settings_fiscal_day_raises_validation_error(self):
        settings = self.env['res.config.settings'].with_context(lang='fa_IR').create({})
        with self.assertRaises(ValidationError):
            settings.write({
                'fiscalyear_last_month': '12',
                'fiscalyear_last_day': 31,
            })

    def test_fiscalyear_decoupled_from_user_language(self):
        """Audit 1.2: Ensure fiscal year dates are identical for English and Persian users."""
        company = self.env.company
        company.jalali_calendar_enabled = True
        company.fiscalyear_last_month = '12'
        company.fiscalyear_last_day = 29

        # Mid-year date: 1404-05-15 (2025-08-06)
        test_date = date(2025, 8, 6)

        # Compute with Persian user
        res_fa = company.with_context(lang='fa_IR').compute_fiscalyear_dates(test_date)
        # Compute with English user
        res_en = company.with_context(lang='en_US').compute_fiscalyear_dates(test_date)

        # Both must compute the exact same Jalali fiscal year bounds!
        self.assertEqual(res_fa['date_from'], res_en['date_from'])
        self.assertEqual(res_fa['date_to'], res_en['date_to'])
        # Start of 1404 is 2025-03-21, end is 2026-03-20
        self.assertEqual(res_fa['date_from'], date(2025, 3, 21))
        self.assertEqual(res_fa['date_to'], date(2026, 3, 20))

    def test_centralized_fiscal_year_at_esfand_boundary_leap_year_1403(self):
        """P1-01: 30 Esfand 1403 (2025-03-20) in leap year MUST be inside fiscal year 1403."""
        company = self.env.company
        company.jalali_calendar_enabled = True
        company.fiscalyear_last_month = '12'
        company.fiscalyear_last_day = 29

        # 30 Esfand 1403 is 2025-03-20 (leap year)
        date_30_esfand = date(2025, 3, 20)
        res = company.compute_fiscalyear_dates(date_30_esfand)

        # Fiscal year 1403 starts 2024-03-20 and ends 2025-03-20
        self.assertEqual(res['date_from'], date(2024, 3, 20))
        self.assertEqual(res['date_to'], date(2025, 3, 20))
        # Ensure test date is strictly within bounds!
        self.assertTrue(res['date_from'] <= date_30_esfand <= res['date_to'])

    def test_centralized_fiscal_year_at_esfand_boundary_normal_year_1404(self):
        """P1-01: 29 Esfand 1404 (2026-03-20) in normal year MUST be inside fiscal year 1404."""
        company = self.env.company
        company.jalali_calendar_enabled = True
        company.fiscalyear_last_month = '12'
        company.fiscalyear_last_day = 29

        # 29 Esfand 1404 is 2026-03-20
        date_29_esfand = date(2026, 3, 20)
        res = company.compute_fiscalyear_dates(date_29_esfand)

        # Fiscal year 1404 starts 2025-03-21 and ends 2026-03-20
        self.assertEqual(res['date_from'], date(2025, 3, 21))
        self.assertEqual(res['date_to'], date(2026, 3, 20))
        self.assertTrue(res['date_from'] <= date_29_esfand <= res['date_to'])

    def test_centralized_fiscal_year_at_farvardin_boundary_1404(self):
        """P1-01: 1 Farvardin 1404 (2025-03-21) is the start of fiscal year 1404."""
        company = self.env.company
        company.jalali_calendar_enabled = True
        company.fiscalyear_last_month = '12'
        company.fiscalyear_last_day = 29

        date_1_farvardin = date(2025, 3, 21)
        res = company.compute_fiscalyear_dates(date_1_farvardin)

        self.assertEqual(res['date_from'], date(2025, 3, 21))
        self.assertEqual(res['date_to'], date(2026, 3, 20))
        self.assertTrue(res['date_from'] <= date_1_farvardin <= res['date_to'])

    def test_account_move_fiscal_year_matches_res_company_exactly(self):
        """P1-01 & P2-03: account.move and res.company must return identical ranges on all dates."""
        company = self.env.company
        company.jalali_calendar_enabled = True
        company.fiscalyear_last_month = '12'
        company.fiscalyear_last_day = 29

        test_dates = [
            date(2024, 3, 20),  # 1403-01-01
            date(2024, 9, 21),  # 1403-06-31
            date(2025, 3, 19),  # 1403-12-29
            date(2025, 3, 20),  # 1403-12-30 (leap year)
            date(2025, 3, 21),  # 1404-01-01
            date(2026, 3, 20),  # 1404-12-29
            date(2026, 3, 21),  # 1405-01-01
        ]

        move = self.env['account.move'].new({'company_id': company.id})
        for dt in test_dates:
            res_company = company.compute_fiscalyear_dates(dt)
            start_m, end_m, start_y, end_y = move._get_jalali_fiscal_year_range(dt)

            self.assertEqual(res_company['date_from'], start_m, f"Start mismatch on {dt}")
            self.assertEqual(res_company['date_to'], end_m, f"End mismatch on {dt}")
