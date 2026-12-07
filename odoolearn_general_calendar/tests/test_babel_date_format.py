from datetime import date, datetime
import babel.dates
from odoo import tools
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestJalaliBabelDateFormat(TransactionCase):

    def test_full_persian_weekday_name_is_not_returned_as_raw_token(self):
        # 2 Mordad 1405 is Friday, 24 July 2026 in Gregorian.
        formatted = tools.format_date(
            self.env,
            date(2026, 7, 24),
            date_format='EEEE',
            lang_code='fa_IR',
        )
        self.assertEqual(formatted, 'جمعه')

    def test_weekday_and_jalali_date_tokens_can_be_combined(self):
        formatted = tools.format_date(
            self.env,
            date(2026, 7, 24),
            date_format='EEEE d MMMM yyyy',
            lang_code='fa_IR',
        )
        self.assertEqual(formatted, 'جمعه 2 مرداد 1405')

    def test_jalali_quarter_uses_season_name(self):
        formatted = tools.format_date(
            self.env,
            date(2026, 7, 24),
            date_format='QQQ yyyy',
            lang_code='fa_IR',
        )
        self.assertEqual(formatted, 'تابستان 1405')

    def test_week_and_year_tokens(self):
        # Week grouping token as used in read_group: "'W'w YYYY"
        formatted = babel.dates.format_date(
            date(2026, 7, 24),
            format="'W'w YYYY",
            locale='fa_IR',
        )
        self.assertTrue(formatted.startswith('W'))
        self.assertIn('1405', formatted)

    def test_format_datetime_with_timezone(self):
        # 2026-03-20 21:00:00 UTC is 2026-03-21 00:30:00 Asia/Tehran
        # In UTC it is 1404-12-29, in Tehran it is 1405-01-01 (Nowruz)!
        dt_utc = datetime(2026, 3, 20, 21, 0, 0)
        formatted_tehran = babel.dates.format_datetime(
            dt_utc,
            format='yyyy/MM/dd',
            tzinfo='Asia/Tehran',
            locale='fa_IR',
        )
        # Tehran is +03:30, so 21:00 + 3:30 becomes 00:30 on March 21 (1405/01/01)!
        self.assertEqual(formatted_tehran, '1405/01/01')

    def test_format_date_with_quoted_literals_not_corrupted(self):
        """P2-10: LDML single-quoted text must not be corrupted by token replacement."""
        dt = datetime(2025, 8, 10, 14, 30, 0)  # 1404-05-19 14:30
        # Format containing literal 'at' which has 'a' token
        formatted = babel.dates.format_datetime(
            dt,
            format="yyyy/MM/dd 'at' HH:mm",
            locale='fa_IR',
        )
        self.assertIn('at', formatted)
        self.assertEqual(formatted, '1404/05/19 at 14:30')

        # Persian literal inside quotes
        formatted_fa = babel.dates.format_datetime(
            dt,
            format="yyyy/MM/dd 'ساعت' HH:mm",
            locale='fa_IR',
        )
        self.assertEqual(formatted_fa, '1404/05/19 ساعت 14:30')

    def test_week_number_at_year_boundary_farvardin(self):
        """P2-15: 1 Farvardin begins Week 1 in Jalali calendar."""
        # 1 Farvardin 1404 is 2025-03-21
        d_farv1 = date(2025, 3, 21)
        formatted = babel.dates.format_date(
            d_farv1,
            format="'W'w yyyy",
            locale='fa_IR',
        )
        self.assertEqual(formatted, 'W1 1404')

    def test_to_datetime_safe_against_stray_percent_and_partial_strings(self):
        """Verify that strings of 16, 18, or non-standard length do not raise stray % ValueError."""
        from odoo import fields
        # Length 16: "YYYY-MM-DD HH:MM"
        dt16 = fields.Datetime.to_datetime("2026-11-14 10:00")
        self.assertEqual(dt16, datetime(2026, 11, 14, 10, 0, 0))

        # Standard 19: "YYYY-MM-DD HH:MM:SS"
        dt19 = fields.Datetime.to_datetime("2026-11-14 10:00:00")
        self.assertEqual(dt19, datetime(2026, 11, 14, 10, 0, 0))

    def test_to_datetime_and_to_date_parse_jalali_strings(self):
        """Verify that Jalali date strings from context/inputs parse directly into correct Gregorian dates."""
        from odoo import fields
        # 1405-08-23 10:00:00 is 2026-11-14 10:00:00
        dt = fields.Datetime.to_datetime("1405-08-23 10:00:00")
        self.assertEqual(dt, datetime(2026, 11, 14, 10, 0, 0))

        # 1405/02/08 is 2026-04-28
        d = fields.Date.to_date("1405/02/08")
        self.assertEqual(d, date(2026, 4, 28))
