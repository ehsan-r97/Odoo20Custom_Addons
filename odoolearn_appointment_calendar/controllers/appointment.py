from datetime import date, datetime
import pytz

from odoo import fields
from odoo.addons.appointment.controllers.appointment import AppointmentController
from odoo.addons.appointment.controllers.calendar import AppointmentCalendarController
from odoo.http import request, route
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as dtf

from odoo.addons.odoolearn_general_calendar.models.res_company import (
    JALALI_MONTHS,
    _gregorian_to_jalali,
    _is_persian_env,
)

JALALI_WEEKDAYS = [
    "دوشنبه",
    "سه‌شنبه",
    "چهارشنبه",
    "پنج‌شنبه",
    "جمعه",
    "شنبه",
    "یکشنبه",
]


def _format_jalali_date(value, include_time=False):
    if isinstance(value, datetime):
        current = value.date()
    elif isinstance(value, date):
        current = value
    else:
        return ""
    year, month, day = _gregorian_to_jalali(current.year, current.month, current.day)
    weekday = JALALI_WEEKDAYS[current.weekday()]
    result = f"{weekday} {day} {JALALI_MONTHS[month - 1]} {year}"
    if include_time and isinstance(value, datetime):
        result = f"{result} {value.hour:02d}:{value.minute:02d}"
    return result


class OdoolearnAppointmentController(AppointmentController):

    @route()
    def appointment_type_id_form(self, *args, **kwargs):
        response = super().appointment_type_id_form(*args, **kwargs)
        if _is_persian_env(request.env) and getattr(response, "qcontext", None):
            dt_str = response.qcontext.get("datetime_str") or response.qcontext.get("datetime")
            if dt_str:
                try:
                    dt_obj = datetime.strptime(dt_str, dtf)
                    response.qcontext["date_locale"] = _format_jalali_date(dt_obj)
                except (ValueError, TypeError):
                    pass
        return response


class OdoolearnAppointmentCalendarController(AppointmentCalendarController):

    @route()
    def appointment_view(self, access_token, *args, **kwargs):
        response = super().appointment_view(access_token, *args, **kwargs)
        if not (_is_persian_env(request.env) and getattr(response, "qcontext", None)):
            return response

        event = response.qcontext.get("event")
        if not event:
            return response

        timezone = (
            request.session.get("timezone")
            or request.env.context.get("tz")
            or event.appointment_type_id.appointment_tz
            or "UTC"
        )
        if event.allday:
            date_start = fields.Date.from_string(event.start_date)
        else:
            date_start = (
                fields.Datetime.from_string(event.start)
                .replace(tzinfo=pytz.utc)
                .astimezone(pytz.timezone(timezone))
            )
        response.qcontext["datetime_start"] = _format_jalali_date(
            date_start,
            include_time=not event.allday,
        )
        return response
