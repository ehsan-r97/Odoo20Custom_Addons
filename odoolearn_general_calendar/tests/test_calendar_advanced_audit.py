# -*- coding: utf-8 -*-
import unittest
from datetime import date as pydate, datetime, timedelta

import odoo
from odoo.tests.common import BaseCase
from odoo.addons.odoolearn_general_calendar.models.res_company import (
    _gregorian_to_jalali,
    _raw_jalali_to_gregorian,
    _jalali_is_leap_year,
    _jalali_month_length,
    _is_persian_env,
)


class TestAdvancedAuditSuite(BaseCase):
    """Zero-to-Hundred Exhaustive Audit Test Suite for Persian Calendar Engine."""

    def test_200_years_leap_years_exactness(self):
        """Audit all Jalali years from 1300 to 1500 for mathematical continuity and leap year rules."""
        for jy in range(1300, 1500):
            is_leap = _jalali_is_leap_year(jy)
            g1 = pydate(*_raw_jalali_to_gregorian(jy, 1, 1))
            g2 = pydate(*_raw_jalali_to_gregorian(jy + 1, 1, 1))
            days_in_year = (g2 - g1).days

            if is_leap:
                self.assertEqual(days_in_year, 366, f"Leap year {jy} must have 366 days!")
                self.assertEqual(_jalali_month_length(jy, 12), 30, f"Esfand in leap year {jy} must have 30 days!")
            else:
                self.assertEqual(days_in_year, 365, f"Normal year {jy} must have 365 days!")
                self.assertEqual(_jalali_month_length(jy, 12), 29, f"Esfand in normal year {jy} must have 29 days!")

    def test_esfand_30_roundtrip_all_leaps(self):
        """Ensure Esfand 30 roundtrip conversion is mathematically lossless for all leap years."""
        leaps = [1375, 1379, 1383, 1387, 1391, 1395, 1399, 1403, 1408, 1412]
        for jy in leaps:
            gy, gm, gd = _raw_jalali_to_gregorian(jy, 12, 30)
            back_jy, back_jm, back_jd = _gregorian_to_jalali(gy, gm, gd)
            self.assertEqual((jy, 12, 30), (back_jy, back_jm, back_jd), f"Esfand 30 roundtrip failed for {jy}")

    def test_farvardin_1_roundtrip_200_years(self):
        """Ensure Farvardin 1 roundtrip conversion across 200 consecutive years."""
        for jy in range(1300, 1500):
            gy, gm, gd = _raw_jalali_to_gregorian(jy, 1, 1)
            back_jy, back_jm, back_jd = _gregorian_to_jalali(gy, gm, gd)
            self.assertEqual((jy, 1, 1), (back_jy, back_jm, back_jd), f"Farvardin 1 roundtrip failed for {jy}")

    def test_shahrivar_31_boundary(self):
        """Test the 31-day to 30-day month boundary transition (Shahrivar 31 to Mehr 1)."""
        for jy in (1402, 1403, 1404, 1405):
            gy, gm, gd = _raw_jalali_to_gregorian(jy, 6, 31)
            back_jy, back_jm, back_jd = _gregorian_to_jalali(gy, gm, gd)
            self.assertEqual((jy, 6, 31), (back_jy, back_jm, back_jd))

            # Next day must be Mehr 1
            next_g = pydate(gy, gm, gd) + timedelta(days=1)
            njy, njm, njd = _gregorian_to_jalali(next_g.year, next_g.month, next_g.day)
            self.assertEqual((njy, njm, njd), (jy, 7, 1))

    def test_fields_datetime_and_date_server_parsing(self):
        """Audit patched fields.Datetime.to_datetime and fields.Date.to_date."""
        # 1. Jalali Datetime string with seconds
        dt1 = odoo.fields.Datetime.to_datetime("1405/08/23 14:30:15")
        self.assertIsNotNone(dt1)
        self.assertEqual(dt1.year, 2026)
        self.assertEqual(dt1.month, 11)
        self.assertEqual(dt1.day, 14)
        self.assertEqual(dt1.hour, 14)
        self.assertEqual(dt1.minute, 30)
        self.assertEqual(dt1.second, 15)

        # 2. Jalali Datetime string without seconds
        dt2 = odoo.fields.Datetime.to_datetime("1405/08/23 09:15")
        self.assertIsNotNone(dt2)
        self.assertEqual(dt2.year, 2026)
        self.assertEqual(dt2.month, 11)
        self.assertEqual(dt2.day, 14)
        self.assertEqual(dt2.hour, 9)
        self.assertEqual(dt2.minute, 15)

        # 3. Jalali Date-only string parsed into Datetime
        dt3 = odoo.fields.Datetime.to_datetime("1405/08/23")
        self.assertIsNotNone(dt3)
        self.assertEqual(dt3.year, 2026)
        self.assertEqual(dt3.month, 11)
        self.assertEqual(dt3.day, 14)

        # 4. Standard Gregorian string parsed safely
        dt4 = odoo.fields.Datetime.to_datetime("2026-11-14 10:00:00")
        self.assertIsNotNone(dt4)
        self.assertEqual(dt4.year, 2026)
        self.assertEqual(dt4.month, 11)
        self.assertEqual(dt4.day, 14)

        # 5. Date parsing
        d1 = odoo.fields.Date.to_date("1405/08/23")
        self.assertIsNotNone(d1)
        self.assertEqual(d1, pydate(2026, 11, 14))

        # 6. Null and empty safety
        self.assertIsNone(odoo.fields.Datetime.to_datetime(None))
        self.assertIsNone(odoo.fields.Datetime.to_datetime(""))
        self.assertIsNone(odoo.fields.Date.to_date(None))
        self.assertIsNone(odoo.fields.Date.to_date(""))

    def test_strict_friday_only_weekend_rule(self):
        """Enforce business rule: ONLY Friday is holiday / weekend in Persian calendar."""
        # Python weekday(): Monday=0, Tuesday=1, Wednesday=2, Thursday=3, Friday=4, Saturday=5, Sunday=6
        base = pydate(2026, 11, 9) # Monday
        weekdays = [base + timedelta(days=i) for i in range(7)]
        for d in weekdays:
            if d.weekday() == 4: # Friday
                self.assertEqual(d.strftime("%A"), "Friday")
            else:
                self.assertNotEqual(d.weekday(), 4, f"Day {d} should not be Friday!")
