import re
from datetime import date as pydate, timedelta

from odoo import fields, models

from .res_company import (
    _compare_month_day,
    _gregorian_to_jalali,
    _is_persian_env,
    _jalali_month_length,
    _jalali_to_gregorian,
)


class AccountMove(models.Model):
    _inherit = "account.move"

    _jalali_sequence_yearly_regex = r'^(?P<prefix1>.*?)(?P<year>((?<=\D)|(?<=^))((13|14|15|19|20|21)?\d{2}))(?P<prefix2>\D+?)(?P<seq>\d*)(?P<suffix>\D*?)$'
    _jalali_sequence_monthly_regex = r'^(?P<prefix1>.*?)(?P<year>((?<=\D)|(?<=^))((13|14|15|19|20|21)\d{2}|(\d{2}(?=\D))))(?P<prefix2>\D*?)(?P<month>(0[1-9]|1[0-2]))(?P<prefix3>\D+?)(?P<seq>\d*)(?P<suffix>\D*?)$'
    _jalali_sequence_year_range_regex = r'^(?:(?P<prefix1>.*?)(?P<year>((?<=\D)|(?<=^))((13|14|15|19|20|21)\d{2}|(\d{2}(?=\D))))(?P<prefix2>\D)(?P<year_end>((?<=\D)|(?<=^))((13|14|15|19|20|21)\d{2}|(\d{2}(?=\D))))(?P<prefix3>\D+?))?(?P<seq>\d*)(?P<suffix>\D*?)$'
    _jalali_sequence_year_range_monthly_regex = r'^(?P<prefix1>.*?)(?P<year>((?<=\D)|(?<=^))((13|14|15|19|20|21)\d{2}|(\d{2}(?=\D))))(?P<prefix2>\D)(?P<year_end>((?<=\D)|(?<=^))((13|14|15|19|20|21)\d{2}|(\d{2}(?=\D))))(?P<prefix3>\D)(?P<month>(0[1-9]|1[0-2]))(?P<prefix4>\D+?)(?P<seq>\d*)(?P<suffix>\D*?)$'

    @property
    def _sequence_yearly_regex(self):
        if self.journal_id.sequence_override_regex:
            return self.journal_id.sequence_override_regex
        if self._use_jalali_move_sequence():
            return self._jalali_sequence_yearly_regex
        return super()._sequence_yearly_regex

    @property
    def _sequence_monthly_regex(self):
        if self.journal_id.sequence_override_regex:
            return self.journal_id.sequence_override_regex
        if self._use_jalali_move_sequence():
            return self._jalali_sequence_monthly_regex
        return super()._sequence_monthly_regex

    @property
    def _sequence_year_range_regex(self):
        if self.journal_id.sequence_override_regex:
            return self.journal_id.sequence_override_regex
        if self._use_jalali_move_sequence():
            return self._jalali_sequence_year_range_regex
        return super()._sequence_year_range_regex

    @property
    def _sequence_year_range_monthly_regex(self):
        if self.journal_id.sequence_override_regex:
            return self.journal_id.sequence_override_regex
        if self._use_jalali_move_sequence():
            return self._jalali_sequence_year_range_monthly_regex
        return super()._sequence_year_range_monthly_regex

    def _use_jalali_move_sequence(self):
        """Determine if Jalali sequence formatting should be applied.

        Decoupled from user language: based on company-level setting.
        Ensures invoices posted by users of different languages (e.g. English vs Persian)
        share the exact same consistent sequence numbers and fiscal years.
        """
        company = self.company_id or self.env.company
        if company and hasattr(company, 'jalali_calendar_enabled'):
            return bool(company.jalali_calendar_enabled)
        return _is_persian_env(self.env)

    def _to_date(self, value):
        if not value:
            return None
        if isinstance(value, pydate):
            return value
        return fields.Date.to_date(value)

    def _jalali_parts_from_date(self, value):
        current = self._to_date(value)
        if not current:
            return None
        return _gregorian_to_jalali(current.year, current.month, current.day)

    def _get_sequence_prefix_value(self, sequence):
        sequence_number_reset = self._deduce_sequence_number_reset(sequence)
        regex = self._sequence_fixed_regex
        if sequence_number_reset == 'year':
            regex = self._sequence_yearly_regex
        elif sequence_number_reset == 'year_range':
            regex = self._sequence_year_range_regex
        elif sequence_number_reset == 'month':
            regex = self._sequence_monthly_regex
        elif sequence_number_reset == 'year_range_month':
            regex = self._sequence_year_range_monthly_regex

        match = re.match(regex, sequence or '')
        if not match:
            return None

        groups = match.groupdict()
        seq_value = groups.get('seq') or ''
        suffix_value = groups.get('suffix') or ''
        trim_length = len(seq_value) + len(suffix_value)
        return sequence[:-trim_length] if trim_length else sequence

    def _get_jalali_year_range(self, current_date):
        jy, _, _ = self._jalali_parts_from_date(current_date)
        date_start = pydate(*_jalali_to_gregorian(jy, 1, 1))
        next_year_start = pydate(*_jalali_to_gregorian(jy + 1, 1, 1))
        date_end = next_year_start - timedelta(days=1)
        return date_start, date_end, jy, None

    def _get_jalali_month_range(self, current_date):
        jy, jm, _ = self._jalali_parts_from_date(current_date)
        date_start = pydate(*_jalali_to_gregorian(jy, jm, 1))
        next_jy, next_jm = (jy + 1, 1) if jm == 12 else (jy, jm + 1)
        next_month_start = pydate(*_jalali_to_gregorian(next_jy, next_jm, 1))
        date_end = next_month_start - timedelta(days=1)
        return date_start, date_end, jy, None

    def _get_jalali_fiscal_year_range(self, current_date):
        """Unified fiscal year calculation matching res.company.compute_fiscalyear_dates exactly."""
        company = self.company_id or self.env.company
        res = company.compute_fiscalyear_dates(current_date)
        date_start = res['date_from']
        date_end = res['date_to']
        start_jy, _, _ = self._jalali_parts_from_date(date_start)
        end_label_jy, _, _ = self._jalali_parts_from_date(date_end)
        return date_start, date_end, start_jy, end_label_jy

    def _get_sequence_date_range(self, reset):
        if not self._use_jalali_move_sequence():
            return super()._get_sequence_date_range(reset)

        current_date = self._to_date(self[self._sequence_date_field])
        if not current_date:
            return super()._get_sequence_date_range(reset)

        if reset == 'year':
            return self._get_jalali_year_range(current_date)
        if reset == 'month':
            return self._get_jalali_month_range(current_date)
        if reset == 'year_range':
            return self._get_jalali_fiscal_year_range(current_date)
        if reset == 'year_range_month':
            month_start, month_end, _, _ = self._get_jalali_month_range(current_date)
            _, _, start_year, end_year = self._get_jalali_fiscal_year_range(current_date)
            return month_start, month_end, start_year, end_year
        return super()._get_sequence_date_range(reset)

    def _get_starting_sequence(self):
        if not self._use_jalali_move_sequence():
            return super()._get_starting_sequence()

        self.ensure_one()
        move_date = self.date or self.invoice_date or fields.Date.context_today(self)
        jy, jm, _ = self._jalali_parts_from_date(move_date)

        fiscal_month = min(max(int(self.company_id.fiscalyear_last_month or 12), 1), 12)
        fiscal_day = max(int(self.company_id.fiscalyear_last_day or 1), 1)
        is_standard_shamsi = (fiscal_month == 12 and fiscal_day >= 29) or (fiscal_month == 3 and fiscal_day in (19, 20, 21))
        is_staggered_year = not is_standard_shamsi and (fiscal_month != 12 or fiscal_day < 29)

        if is_staggered_year:
            _, _, start_year, end_year = self._get_jalali_fiscal_year_range(move_date)
            year_part = "%02d-%02d" % (start_year % 100, end_year % 100)
        else:
            year_part = "%04d" % jy

        if self.journal_id.type in ['sale', 'bank', 'cash', 'credit']:
            starting_sequence = "%s/%s/%s" % (self.journal_id.code, year_part, '0000' if is_staggered_year else '00000')
        else:
            if self.journal_id.is_self_billing:
                partner_identifier = str(self.partner_id.commercial_partner_id.id) if self.partner_id else self.env._('[Partner id]')
                starting_sequence = "%s%s/%s/%02d/0000" % (
                    self.journal_id.code,
                    partner_identifier.zfill(5),
                    year_part,
                    jm,
                )
            else:
                starting_sequence = "%s/%s/%02d/0000" % (self.journal_id.code, year_part, jm)

        if self.journal_id.refund_sequence and (self.is_refund() if hasattr(self, 'is_refund') else self.move_type in ('out_refund', 'in_refund')):
            starting_sequence = "R" + starting_sequence
        if self.journal_id.payment_sequence and (self.origin_payment_id or self.env.context.get('is_payment')):
            starting_sequence = "P" + starting_sequence
        return starting_sequence

    def _sequence_matches_date(self):
        if not self._use_jalali_move_sequence():
            return super()._sequence_matches_date()

        self.ensure_one()
        current_date = self._to_date(self[self._sequence_date_field])
        sequence = self[self._sequence_field]
        if not sequence or not current_date:
            return True

        format_values = self._get_sequence_format_param(sequence)[1]
        sequence_number_reset = self._deduce_sequence_number_reset(sequence)
        date_start, date_end, forced_year_start, forced_year_end = self._get_sequence_date_range(sequence_number_reset)
        jy, jm, _ = self._jalali_parts_from_date(current_date)
        range_start_year = forced_year_start or self._jalali_parts_from_date(date_start)[0]
        range_end_year = forced_year_end or self._jalali_parts_from_date(date_end)[0]

        year_match = (
            (not format_values['year'] or self._year_match(format_values['year'], range_start_year))
            and (not format_values['year_end'] or self._year_match(format_values['year_end'], range_end_year))
        )
        month_match = not format_values['month'] or format_values['month'] == jm
        return year_match and month_match

    def _get_next_sequence_format(self):
        if not self._use_jalali_move_sequence():
            return super()._get_next_sequence_format()

        self.ensure_one()
        starting_sequence = self._get_starting_sequence()
        current_prefix = self._get_sequence_prefix_value(starting_sequence)
        last_sequence = self._get_last_sequence(with_prefix=current_prefix)
        new = not last_sequence
        if new:
            last_sequence = starting_sequence

        format_string, format_values = self._get_sequence_format_param(last_sequence)
        if new:
            sequence_number_reset = self._deduce_sequence_number_reset(last_sequence)
            date_start, date_end, forced_year_start, forced_year_end = self._get_sequence_date_range(sequence_number_reset)
            format_values['seq'] = 0
            format_values['year'] = self._truncate_year_to_length(forced_year_start or date_start.year, format_values['year_length'])
            format_values['year_end'] = self._truncate_year_to_length(forced_year_end or date_end.year, format_values['year_end_length'])
            format_values['month'] = self._jalali_parts_from_date(self[self._sequence_date_field])[1]
        return format_string, format_values
