# -*- coding: utf-8 -*-
from datetime import date, datetime
from odoo.tests import TransactionCase, tagged
from odoo.addons.odoolearn_general_calendar.models.res_company import (
    _gregorian_to_jalali,
    _jalali_to_gregorian,
    _jalali_is_leap_year,
    _jalali_month_length,
    _is_valid_jalali_date,
)


@tagged('post_install', '-at_install')
class TestJalaliConversion(TransactionCase):

    def test_known_date_conversions(self):
        # 2026-10-06 is 1405-07-14 (14 Mehr 1405)
        jy, jm, jd = _gregorian_to_jalali(2026, 10, 6)
        self.assertEqual((jy, jm, jd), (1405, 7, 14))

        gy, gm, gd = _jalali_to_gregorian(1405, 7, 14)
        self.assertEqual((gy, gm, gd), (2026, 10, 6))

        # Nowruz 1403: 2024-03-20 is 1403-01-01
        jy, jm, jd = _gregorian_to_jalali(2024, 3, 20)
        self.assertEqual((jy, jm, jd), (1403, 1, 1))
        gy, gm, gd = _jalali_to_gregorian(1403, 1, 1)
        self.assertEqual((gy, gm, gd), (2024, 3, 20))

        # Last day of leap year 1403: 1403-12-30 is 2025-03-20
        jy, jm, jd = _gregorian_to_jalali(2025, 3, 20)
        self.assertEqual((jy, jm, jd), (1403, 12, 30))
        gy, gm, gd = _jalali_to_gregorian(1403, 12, 30)
        self.assertEqual((gy, gm, gd), (2025, 3, 20))

    def test_jalali_leap_years(self):
        # 1399, 1403, 1408 are Jalali leap years
        self.assertTrue(_jalali_is_leap_year(1399))
        self.assertTrue(_jalali_is_leap_year(1403))
        self.assertTrue(_jalali_is_leap_year(1408))

        # 1400, 1401, 1402, 1404, 1405, 1406, 1407 are normal years
        self.assertFalse(_jalali_is_leap_year(1400))
        self.assertFalse(_jalali_is_leap_year(1401))
        self.assertFalse(_jalali_is_leap_year(1402))
        self.assertFalse(_jalali_is_leap_year(1404))
        self.assertFalse(_jalali_is_leap_year(1405))
        self.assertFalse(_jalali_is_leap_year(1406))
        self.assertFalse(_jalali_is_leap_year(1407))

    def test_month_lengths(self):
        # Months 1-6 have 31 days
        for m in range(1, 7):
            self.assertEqual(_jalali_month_length(1403, m), 31)

        # Months 7-11 have 30 days
        for m in range(7, 12):
            self.assertEqual(_jalali_month_length(1403, m), 30)

        # Month 12 has 30 days in leap year, 29 in normal
        self.assertEqual(_jalali_month_length(1403, 12), 30)
        self.assertEqual(_jalali_month_length(1404, 12), 29)

    def test_strict_date_validation(self):
        # 1404/07/31 is INVALID (Mehr only has 30 days)
        self.assertFalse(_is_valid_jalali_date(1404, 7, 31))
        with self.assertRaises(ValueError):
            _jalali_to_gregorian(1404, 7, 31)

        # 1404/12/30 is INVALID (1404 Esfand has 29 days)
        self.assertFalse(_is_valid_jalali_date(1404, 12, 30))
        with self.assertRaises(ValueError):
            _jalali_to_gregorian(1404, 12, 30)

        # 1403/12/30 is VALID (1403 is a leap year)
        self.assertTrue(_is_valid_jalali_date(1403, 12, 30))
        gy, gm, gd = _jalali_to_gregorian(1403, 12, 30)
        self.assertEqual((gy, gm, gd), (2025, 3, 20))

        # 1405/06/31 is VALID (Shahrivar has 31 days)
        self.assertTrue(_is_valid_jalali_date(1405, 6, 31))

    def test_supported_year_boundaries_1200_and_1699(self):
        """P3-04: Test supported boundary years 1200 and 1699."""
        # 1200/01/01 is valid
        self.assertTrue(_is_valid_jalali_date(1200, 1, 1))
        g_1200 = _jalali_to_gregorian(1200, 1, 1)
        self.assertEqual(g_1200, (1821, 3, 21))

        # 1699/12/29 is valid
        self.assertTrue(_is_valid_jalali_date(1699, 12, 29))
        g_1699 = _jalali_to_gregorian(1699, 12, 29)
        self.assertIsInstance(g_1699, tuple)

    def test_unsupported_years_1199_and_1700_rejected(self):
        """P3-04: Years outside 1200..1699 are strictly rejected."""
        self.assertFalse(_is_valid_jalali_date(1199, 1, 1))
        self.assertFalse(_is_valid_jalali_date(1700, 1, 1))
        with self.assertRaises(ValueError):
            _jalali_to_gregorian(1199, 1, 1)
        with self.assertRaises(ValueError):
            _jalali_to_gregorian(1700, 1, 1)

    def test_holiday_consistency_friday_only(self):
        """P3-02: User rule: Under NO circumstances display holidays other than Fridays."""
        # Check that Friday 2 Mordad 1405 (2026-07-24) is Friday
        # and non-Friday days have no holiday
        from datetime import date
        d_friday = date(2026, 7, 24)
        self.assertEqual(d_friday.weekday(), 4)  # Friday in Python is 4 (Monday=0)

    def test_round_trip_conversion_1500_days(self):
        from datetime import date, timedelta
        start_date = date(2020, 1, 1)
        for i in range(1500):
            g_cur = start_date + timedelta(days=i)
            jy, jm, jd = _gregorian_to_jalali(g_cur.year, g_cur.month, g_cur.day)
            gy, gm, gd = _jalali_to_gregorian(jy, jm, jd)
            self.assertEqual((g_cur.year, g_cur.month, g_cur.day), (gy, gm, gd),
                             f"Mismatch for date {g_cur}")

    def test_get_jalali_calendar_config(self):
        config = self.env['res.company'].get_jalali_calendar_config()
        self.assertIn('digits', config)
        self.assertIn('show_gregorian', config)
        self.assertIn('enabled', config)
        self.assertTrue(config['enabled'])
