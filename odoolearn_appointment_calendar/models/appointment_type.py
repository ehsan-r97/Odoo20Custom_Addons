from datetime import datetime, timedelta
import pytz

from odoo import models
from odoo.tools.misc import babel_locale_parse, get_lang

from odoo.addons.odoolearn_general_calendar.models.res_company import (
    JALALI_MONTHS,
    _gregorian_to_jalali,
    _is_persian_env,
    _jalali_to_gregorian,
)


def _shift_jalali_month(year, month, offset):
    absolute_month = year * 12 + month - 1 + offset
    shifted_year, shifted_month_index = divmod(absolute_month, 12)
    return shifted_year, shifted_month_index + 1


def _jalali_month_bounds(year, month):
    date_from = datetime(*_jalali_to_gregorian(year, month, 1)).date()
    next_year, next_month = _shift_jalali_month(year, month, 1)
    date_to = datetime(*_jalali_to_gregorian(next_year, next_month, 1)).date() - timedelta(days=1)
    return date_from, date_to


class AppointmentType(models.Model):
    _inherit = "appointment.type"

    def _odoolearn_display_bounds(self, timezone, reference_date):
        """Mirror Odoo's slot horizon so only relevant Jalali months are shown."""
        try:
            requested_tz = pytz.timezone(timezone)
        except pytz.UnknownTimeZoneError:
            requested_tz = pytz.timezone(self.appointment_tz)

        now = datetime.utcnow()
        unique_slots = self.slot_ids.filtered(lambda slot: slot.slot_type == "unique")
        if self.category == "custom" and unique_slots:
            start_first_slot = min(unique_slots.mapped("start_datetime"))
            first_day = requested_tz.fromutc(
                start_first_slot if reference_date < start_first_slot else reference_date
            )
            last_day = requested_tz.fromutc(max(unique_slots.mapped("end_datetime")))
        elif self.category == "punctual":
            first_day = requested_tz.fromutc(self.start_datetime if self.start_datetime > now else now)
            last_day = requested_tz.fromutc(self.end_datetime)
        else:
            first_day = requested_tz.fromutc(
                reference_date + timedelta(hours=self.min_schedule_hours)
            )
            last_day = requested_tz.fromutc(
                reference_date + timedelta(days=self.max_schedule_days)
            )
        return requested_tz, first_day, last_day

    def _odoolearn_build_jalali_months(
        self,
        source_months,
        timezone,
        reference_date,
    ):
        requested_tz, first_day, last_day = self._odoolearn_display_bounds(
            timezone,
            reference_date,
        )

        source_days = {}
        for source_month in source_months:
            for week in source_month.get("weeks", []):
                for day in week:
                    if not day.get("mute_cls") or day.get("slots"):
                        key = str(day.get("day"))
                        source_days[key] = day

        locale = babel_locale_parse(get_lang(self.env).code)
        today = requested_tz.fromutc(reference_date).date()
        start_year, start_month, _ = _gregorian_to_jalali(
            first_day.year,
            first_day.month,
            first_day.day,
        )
        end_year, end_month, _ = _gregorian_to_jalali(
            last_day.year,
            last_day.month,
            last_day.day,
        )

        first_week_day = locale.first_week_day if hasattr(locale, "first_week_day") else 5

        months = []
        current_year, current_month = start_year, start_month
        while (current_year, current_month) <= (end_year, end_month):
            month_start, month_end = _jalali_month_bounds(current_year, current_month)

            leading_days = (month_start.weekday() - first_week_day) % 7
            grid_start = month_start - timedelta(days=leading_days)
            trailing_days = (first_week_day - month_end.weekday() - 1) % 7
            grid_end = month_end + timedelta(days=trailing_days)

            weeks = []
            has_availabilities = False
            current_day = grid_start
            while current_day <= grid_end:
                week = []
                for _index in range(7):
                    day_year, day_month, display_day = _gregorian_to_jalali(
                        current_day.year,
                        current_day.month,
                        current_day.day,
                    )
                    is_current_month = (day_year, day_month) == (current_year, current_month)
                    source_day = source_days.get(str(current_day), {})
                    day_slots = source_day.get("slots", []) if is_current_month else []
                    has_availabilities = has_availabilities or bool(day_slots)

                    # CRITICAL CONSTRAINT: Under NO circumstances display or calculate any holidays other than Fridays.
                    # In Python weekday: Monday=0, Tuesday=1, Wednesday=2, Thursday=3, Friday=4, Saturday=5, Sunday=6
                    is_friday = (current_day.weekday() == 4)
                    weekend_cls = "o_weekend text-bg-light" if is_friday else None

                    is_today = (current_day == today and is_current_month)
                    is_tomorrow = (current_day == today + timedelta(days=1) and is_current_month)

                    week.append({
                        "day": str(current_day),
                        "day_number": display_day,
                        "display_day": display_day,
                        "slots": day_slots,
                        "mute_cls": "opacity-50" if is_current_month else "d-none",
                        "weekend_cls": weekend_cls,
                        "today_cls": "o_today" if is_today else None,
                        "tomorrow_cls": "o_tomorrow" if is_tomorrow else None,
                    })
                    current_day += timedelta(days=1)
                weeks.append(week)

            months.append({
                "id": len(months),
                "month": f"{JALALI_MONTHS[current_month - 1]} {current_year}",
                "weeks": weeks,
                "has_availabilities": has_availabilities,
                "month_number": current_month,
                "year_number": current_year,
                "jalali_year": current_year,
                "jalali_month": current_month,
            })
            current_year, current_month = _shift_jalali_month(
                current_year,
                current_month,
                1,
            )
        return months

    def _get_appointment_slots(
        self,
        timezone,
        filter_users=None,
        filter_resources=None,
        asked_capacity=1,
        asked_month=None,
        reference_date=None,
        **kwargs,
    ):
        effective_reference_date = reference_date or datetime.utcnow()
        source_months = super()._get_appointment_slots(
            timezone,
            filter_users=filter_users,
            filter_resources=filter_resources,
            asked_capacity=asked_capacity,
            asked_month=asked_month,
            reference_date=effective_reference_date,
            **kwargs,
        )
        if not source_months or not _is_persian_env(self.env):
            return source_months

        return self._odoolearn_build_jalali_months(
            source_months,
            timezone,
            effective_reference_date,
        )
