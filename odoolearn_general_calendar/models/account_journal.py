# -*- coding: utf-8 -*-
from datetime import datetime, timedelta
import json
import random
from babel.dates import format_date

from odoo import models, api, fields, _
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DF
from .res_company import _gregorian_to_jalali, _is_persian_env

JALALI_MONTHS_LONG = [
    "فروردین", "اردیبهشت", "خرداد",
    "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر",
    "دی", "بهمن", "اسفند",
]


def _to_persian_digits(s):
    persian_digits = {'0': '۰', '1': '۱', '2': '۲', '3': '۳', '4': '۴', '5': '۵', '6': '۶', '7': '۷', '8': '۸', '9': '۹'}
    return ''.join(persian_digits.get(c, c) for c in str(s))


class AccountJournal(models.Model):
    _inherit = "account.journal"

    def _get_bank_cash_graph_data(self):
        jalali_journals = self.filtered(lambda j: j.company_id.jalali_calendar_enabled)
        gregorian_journals = self - jalali_journals
        result = {}
        if gregorian_journals:
            result.update(super(AccountJournal, gregorian_journals)._get_bank_cash_graph_data())
        if not jalali_journals:
            return result

        today = fields.Date.context_today(self)
        last_month = today - timedelta(days=30)

        def make_builder(use_persian_digits):
            def build_graph_data(dt_val, amount, currency):
                date_obj = dt_val.date() if isinstance(dt_val, datetime) else dt_val
                jy, jm, jd = _gregorian_to_jalali(date_obj.year, date_obj.month, date_obj.day)
                m_name = JALALI_MONTHS_LONG[jm - 1]
                if use_persian_digits:
                    d_str = _to_persian_digits(jd)
                    y_str = _to_persian_digits(jy)
                else:
                    d_str = str(jd)
                    y_str = str(jy)

                name = f"{d_str} {m_name} {y_str}"
                short_name = f"{d_str} {m_name}"
                return {'x': short_name, 'y': currency.round(amount), 'name': name}
            return build_graph_data

        query = """
            SELECT move.journal_id,
                   move.date,
                   SUM(st_line.amount) AS amount
              FROM account_bank_statement_line st_line
              JOIN account_move move ON move.id = st_line.move_id
             WHERE move.journal_id = ANY(%s)
               AND move.date > %s
               AND move.company_id = ANY(%s)
          GROUP BY move.date, move.journal_id
          ORDER BY move.date DESC
        """
        self.env.cr.execute(query, (jalali_journals.ids, last_month, self.env.companies.ids))
        from collections import defaultdict
        query_result = defaultdict(list)
        for vals in self.env.cr.dictfetchall():
            query_result[vals['journal_id']].append(vals)

        for journal in jalali_journals:
            use_digits = (journal.company_id.jalali_calendar_digits == 'persian')
            build_graph_data = make_builder(use_digits)
            graph_title, graph_key = journal._graph_title_and_key()
            currency = journal.currency_id or self.env['res.currency'].browse(journal.company_id.sudo().currency_id.id)
            journal_result = query_result[journal.id]

            color = '#2563eb'
            is_sample_data = not journal_result and not journal.has_statement_lines

            data = []
            if is_sample_data:
                for i in range(30, 0, -5):
                    current_date = today + timedelta(days=-i)
                    data.append(build_graph_data(current_date, random.randint(-5, 15), currency))
                    graph_key = _('Sample data')
            else:
                last_balance = journal.current_statement_balance
                if not journal_result or journal_result[0]['date'] < today.date():
                    data.append(build_graph_data(today, last_balance, currency))
                date = today
                amount = last_balance
                for val in journal_result:
                    date = val['date']
                    data[:0] = [build_graph_data(date, amount, currency)]
                    amount -= val['amount']

                if date.strftime(DF) != last_month.strftime(DF):
                    data[:0] = [build_graph_data(last_month, amount, currency)]

            result[journal.id] = [{'values': data, 'title': graph_title, 'key': graph_key, 'area': True, 'color': color, 'is_sample_data': is_sample_data}]
        return result

    def _get_sale_purchase_graph_data(self):
        jalali_journals = self.filtered(lambda j: j.company_id.jalali_calendar_enabled)
        gregorian_journals = self - jalali_journals
        result = {}
        if gregorian_journals:
            result.update(super(AccountJournal, gregorian_journals)._get_sale_purchase_graph_data())
        if not jalali_journals:
            return result

        today = fields.Date.today()
        # In Persian calendar, the week starts on Saturday
        # Python weekday(): Monday is 0, ..., Friday is 4, Saturday is 5, Sunday is 6
        days_since_saturday = (today.weekday() - 5) % 7
        first_day_of_week = today - timedelta(days=days_since_saturday)

        self.env.cr.execute("""
            SELECT move.journal_id,
                   COALESCE(SUM(move.amount_residual_signed) FILTER (WHERE invoice_date_due < %(start_week1)s), 0) AS total_before,
                   COALESCE(SUM(move.amount_residual_signed) FILTER (WHERE invoice_date_due >= %(start_week1)s AND invoice_date_due < %(start_week2)s), 0) AS total_week1,
                   COALESCE(SUM(move.amount_residual_signed) FILTER (WHERE invoice_date_due >= %(start_week2)s AND invoice_date_due < %(start_week3)s), 0) AS total_week2,
                   COALESCE(SUM(move.amount_residual_signed) FILTER (WHERE invoice_date_due >= %(start_week3)s AND invoice_date_due < %(start_week4)s), 0) AS total_week3,
                   COALESCE(SUM(move.amount_residual_signed) FILTER (WHERE invoice_date_due >= %(start_week4)s AND invoice_date_due < %(start_week5)s), 0) AS total_week4,
                   COALESCE(SUM(move.amount_residual_signed) FILTER (WHERE invoice_date_due >= %(start_week5)s), 0) AS total_after
              FROM account_move move
             WHERE move.journal_id = ANY(%(journal_ids)s)
               AND move.state = 'posted'
               AND move.payment_state in ('not_paid', 'partial')
               AND move.move_type IN %(invoice_types)s
               AND move.company_id = ANY(%(company_ids)s)
          GROUP BY move.journal_id
        """, {
            'invoice_types': tuple(self.env['account.move'].get_invoice_types(True)),
            'journal_ids': jalali_journals.ids,
            'company_ids': self.env.companies.ids,
            'start_week1': first_day_of_week + timedelta(days=-7),
            'start_week2': first_day_of_week + timedelta(days=0),
            'start_week3': first_day_of_week + timedelta(days=7),
            'start_week4': first_day_of_week + timedelta(days=14),
            'start_week5': first_day_of_week + timedelta(days=21),
        })
        query_results = {r['journal_id']: r for r in self.env.cr.dictfetchall()}
        for journal in jalali_journals:
            use_persian_digits = (journal.company_id.jalali_calendar_digits == 'persian')
            currency = journal.currency_id or self.env['res.currency'].browse(journal.company_id.sudo().currency_id.id)
            graph_title, graph_key = journal._graph_title_and_key()
            sign = 1 if journal.type == 'sale' else -1
            journal_data = query_results.get(journal.id)
            data = []

            # Label for overdue / past bills
            data.append({'label': 'سررسید گذشته', 'type': 'past'})

            for i in range(-1, 3):
                if i == 0:
                    label = 'این هفته'
                else:
                    start_week = first_day_of_week + timedelta(days=i * 7)
                    end_week = start_week + timedelta(days=6)

                    s_jy, s_jm, s_jd = _gregorian_to_jalali(start_week.year, start_week.month, start_week.day)
                    e_jy, e_jm, e_jd = _gregorian_to_jalali(end_week.year, end_week.month, end_week.day)

                    s_m_name = JALALI_MONTHS_LONG[s_jm - 1]
                    e_m_name = JALALI_MONTHS_LONG[e_jm - 1]

                    if use_persian_digits:
                        s_d_str = _to_persian_digits(s_jd)
                        e_d_str = _to_persian_digits(e_jd)
                    else:
                        s_d_str = str(s_jd)
                        e_d_str = str(e_jd)

                    if s_jm == e_jm:
                        label = f"{s_d_str} - {e_d_str} {e_m_name}"
                    else:
                        label = f"{s_d_str} {s_m_name} - {e_d_str} {e_m_name}"

                data.append({'label': label, 'type': 'past' if i < 0 else 'future'})

            # Label for not due / future bills
            data.append({'label': 'سررسید نشده', 'type': 'future'})

            is_sample_data = not journal_data
            if not is_sample_data:
                data[0]['value'] = currency.round(sign * journal_data['total_before'])
                data[1]['value'] = currency.round(sign * journal_data['total_week1'])
                data[2]['value'] = currency.round(sign * journal_data['total_week2'])
                data[3]['value'] = currency.round(sign * journal_data['total_week3'])
                data[4]['value'] = currency.round(sign * journal_data['total_week4'])
                data[5]['value'] = currency.round(sign * journal_data['total_after'])
            else:
                for index in range(6):
                    data[index]['type'] = 'o_sample_data'
                    data[index]['value'] = random.randint(0, 20)
                    graph_key = _('Sample data')

            result[journal.id] = [{'values': data, 'title': graph_title, 'key': graph_key, 'is_sample_data': is_sample_data}]
        return result
