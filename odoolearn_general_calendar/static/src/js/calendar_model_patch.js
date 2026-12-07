/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { CalendarModel } from "@web/views/calendar/calendar_model";
import { gregorianToJalali, jalaliToGregorian, isJalaliActive } from "./jalali_utils";

function isPersianLocale() {
    return isJalaliActive();
}

function toJalali(date) {
    if (!date) return null;
    const j = gregorianToJalali(date.year, date.month, date.day);
    return { year: j.jy, month: j.jm, day: j.jd };
}

function jalaliToLuxon(year, month, day) {
    const g = jalaliToGregorian(year, month, day);
    return luxon.DateTime.local(g.gy, g.gm, g.gd);
}

patch(CalendarModel.prototype, {
    computeRange() {
        if (!isPersianLocale() || !["month", "year"].includes(this.meta.scale)) {
            return super.computeRange();
        }

        const j = toJalali(this.meta.date);
        if (!j) {
            return super.computeRange();
        }

        let start;
        let nextPeriodStart;
        if (this.meta.scale === "month") {
            start = jalaliToLuxon(j.year, j.month, 1);
            const nextMonth =
                j.month === 12
                    ? { year: j.year + 1, month: 1 }
                    : { year: j.year, month: j.month + 1 };
            nextPeriodStart = jalaliToLuxon(nextMonth.year, nextMonth.month, 1);
        } else {
            start = jalaliToLuxon(j.year, 1, 1);
            nextPeriodStart = jalaliToLuxon(j.year + 1, 1, 1);
        }

        if (!start || !nextPeriodStart) {
            return super.computeRange();
        }

        return {
            start: start.startOf("day"),
            end: nextPeriodStart.minus({ days: 1 }).endOf("day"),
        };
    },
});
