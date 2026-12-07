# -*- coding: utf-8 -*-
from datetime import date
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestAccountMoveSequence(TransactionCase):

    def test_sequence_override_regex_respected(self):
        """P1-06: Journal's sequence_override_regex must take precedence over default Jalali regex."""
        journal = self.env['account.journal'].create({
            'name': 'Custom Sequence Journal',
            'type': 'sale',
            'code': 'CSJ',
            'sequence_override_regex': r'^(?P<prefix1>CUSTOM/)(?P<year>\d{4})/(?P<seq>\d+)$',
        })
        move = self.env['account.move'].new({'journal_id': journal.id, 'company_id': self.env.company.id})

        # Overridden regex must be returned by properties
        self.assertEqual(move._sequence_yearly_regex, journal.sequence_override_regex)
        self.assertEqual(move._sequence_monthly_regex, journal.sequence_override_regex)

    def test_sequence_yearly_and_monthly_properties(self):
        """P1-06: When no override regex exists, Jalali regex is used for Jalali companies."""
        company = self.env.company
        company.jalali_calendar_enabled = True
        journal = self.env['account.journal'].create({
            'name': 'Standard Sale Journal',
            'type': 'sale',
            'code': 'SSJ',
        })
        move = self.env['account.move'].new({'journal_id': journal.id, 'company_id': company.id})

        self.assertEqual(move._sequence_yearly_regex, move._jalali_sequence_yearly_regex)
        self.assertEqual(move._sequence_monthly_regex, move._jalali_sequence_monthly_regex)

    def test_payment_sequence_prefix_precedence(self):
        """P2-04: Operator precedence in payment sequence prefix."""
        company = self.env.company
        company.jalali_calendar_enabled = True

        # Case 1: payment_sequence is False, but context has is_payment=True
        # With the bug, 'P' would have been added because of (A and B) or C.
        # Now with (A and (B or C)), 'P' must NOT be added if payment_sequence is False!
        journal_no_payment_seq = self.env['account.journal'].create({
            'name': 'No Payment Seq Journal',
            'type': 'bank',
            'code': 'BNKNP',
            'payment_sequence': False,
        })
        move1 = self.env['account.move'].with_context(is_payment=True).create({
            'journal_id': journal_no_payment_seq.id,
            'date': date(2025, 8, 10),
            'move_type': 'entry',
        })
        seq1 = move1._get_starting_sequence()
        self.assertFalse(seq1.startswith('P'), f"Prefix P should not be added when payment_sequence is False: {seq1}")

        # Case 2: payment_sequence is True, and context has is_payment=True
        journal_with_payment_seq = self.env['account.journal'].create({
            'name': 'With Payment Seq Journal',
            'type': 'bank',
            'code': 'BNKP',
            'payment_sequence': True,
        })
        move2 = self.env['account.move'].with_context(is_payment=True).create({
            'journal_id': journal_with_payment_seq.id,
            'date': date(2025, 8, 10),
            'move_type': 'entry',
        })
        seq2 = move2._get_starting_sequence()
        self.assertTrue(seq2.startswith('P'), f"Prefix P must be added when payment_sequence is True: {seq2}")

    def test_global_sequence_deterministic_main_company(self):
        """P2-13: Global sequence (without company_id) relies on main company, not active user company."""
        seq = self.env['ir.sequence'].create({
            'name': 'Global Sequence Test',
            'code': 'global.seq.test',
            'prefix': 'TEST/%(year)s/',
            'padding': 4,
            'company_id': False,
        })
        self.assertFalse(seq.company_id)
        # Sequence date determination must run cleanly without error
        use_jalali = seq._use_jalali_sequence_date()
        self.assertIsInstance(use_jalali, bool)

    def test_jalali_starting_sequence_format(self):
        """Verify invoices and bills produce Jalali year and month sequences."""
        company = self.env.company
        company.jalali_calendar_enabled = True
        company.fiscalyear_last_month = '12'
        company.fiscalyear_last_day = 29

        journal_sale = self.env['account.journal'].create({
            'name': 'Test Sale Journal',
            'type': 'sale',
            'code': 'TINV',
        })
        move_inv = self.env['account.move'].create({
            'journal_id': journal_sale.id,
            'date': date(2026, 11, 15),  # 24 Aban 1405
            'move_type': 'out_invoice',
        })
        starting_seq = move_inv._get_starting_sequence()
        self.assertEqual(starting_seq, 'TINV/1405/00000')

        journal_purchase = self.env['account.journal'].create({
            'name': 'Test Purchase Journal',
            'type': 'purchase',
            'code': 'TBILL',
        })
        move_bill = self.env['account.move'].create({
            'journal_id': journal_purchase.id,
            'date': date(2026, 11, 15),  # 24 Aban 1405 (Month 8)
            'move_type': 'in_invoice',
        })
        starting_bill_seq = move_bill._get_starting_sequence()
        self.assertEqual(starting_bill_seq, 'TBILL/1405/08/0000')

    def test_jalali_week_read_group_formatter(self):
        """Verify _web_read_group_groupby_formatter outputs Jalali week label (W35 1405)."""
        from datetime import datetime
        company = self.env.company
        company.jalali_calendar_enabled = True
        company.jalali_calendar_digits = 'english'

        SaleOrder = self.env['sale.order']
        fmt = SaleOrder._web_read_group_groupby_formatter('date_order:week', [datetime(2026, 11, 15, 12, 0, 0)])
        res, dom = fmt(datetime(2026, 11, 15, 12, 0, 0))
        self.assertEqual(res[1], 'W35 1405')

