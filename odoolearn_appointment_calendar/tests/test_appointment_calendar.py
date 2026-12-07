from datetime import datetime, date
from odoo.tests import TransactionCase, tagged
from odoo.addons.odoolearn_general_calendar.models.res_company import (
    _gregorian_to_jalali,
    _jalali_to_gregorian,
)


@tagged("post_install", "-at_install")
class TestAppointmentCalendar(TransactionCase):

    def test_appointment_jalali_months_builder(self):
        env_fa = self.env(context={"lang": "fa_IR"})
        appt_type = env_fa["appointment.type"].create({
            "name": "Persian Test Appointment",
            "category": "recurring",
            "min_schedule_hours": 1,
            "max_schedule_days": 30,
        })
        self.assertTrue(appt_type)

        test_ref = datetime(2025, 4, 15, 10, 0, 0)
        source_months = [{
            "id": 0,
            "month": "April 2025",
            "weeks": [[{
                "day": "2025-04-15",
                "day_number": 15,
                "slots": [{"datetime": "2025-04-15 10:00:00"}],
                "mute_cls": "opacity-50",
            }]],
            "has_availabilities": True,
        }]

        jalali_months = appt_type._odoolearn_build_jalali_months(
            source_months, "Asia/Tehran", test_ref
        )
        self.assertTrue(jalali_months, "Should return list of Jalali months")
        first_m = jalali_months[0]
        self.assertEqual(first_m["jalali_year"], 1404)
        self.assertEqual(first_m["jalali_month"], 1)

        # Verify strict Friday-only holiday rule:
        # Every day that is Friday must have weekend_cls, and NO other day may have it!
        for m in jalali_months:
            for w in m["weeks"]:
                for d in w:
                    day_date = date.fromisoformat(d["day"])
                    if day_date.weekday() == 4:  # Friday
                        self.assertEqual(d["weekend_cls"], "o_weekend text-bg-light", "Friday must be marked as weekend")
                    else:
                        self.assertIsNone(d["weekend_cls"], f"Day {day_date} (weekday {day_date.weekday()}) must NOT have weekend_cls")

    def test_format_jalali_date(self):
        from odoo.addons.odoolearn_appointment_calendar.controllers.appointment import _format_jalali_date
        dt = datetime(2025, 3, 21, 14, 30)
        formatted = _format_jalali_date(dt, include_time=True)
        self.assertIn("1", formatted)
        self.assertIn("1404", formatted)
        self.assertIn("14:30", formatted)