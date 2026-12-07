/** @odoo-module **/

import { CalendarController } from "@web/views/calendar/calendar_controller";
import { patch } from "@web/core/utils/patch";
import { localization } from "@web/core/l10n/localization";
import {
    gregorianToJalali,
    jalaliToGregorian,
    toPersianDigits,
    toEnglishDigits,
    formatCompanyDigits,
    isJalaliActive,
    JALALI_MONTHS,
    JALALI_MONTHS_SHORT,
} from "./jalali_utils";

function isPersianLocale() {
    return isJalaliActive();
}

function toJalali(date) {
    if (!date) return null;
    const j = gregorianToJalali(date.year, date.month, date.day);
    return { year: j.jy, month: j.jm, day: j.jd };
}

function toGregorianDate(year, month, day = 1) {
    const g = jalaliToGregorian(year, month, day);
    return luxon.DateTime.local(g.gy, g.gm, g.gd).startOf("day");
}

function formatControllerDigits(env, val) {
    if (val === null || val === undefined) return "";
    const service = env?.services?.persian_calendar;
    if (service && typeof service.toDigits === "function") {
        return service.toDigits(val);
    }
    return formatCompanyDigits(val);
}

function toJYear(date) {
    const j = toJalali(date);
    return j ? String(j.year) : "";
}

function toJMonthName(date) {
    const j = toJalali(date);
    return j ? JALALI_MONTHS[j.month - 1] : "";
}

function toJMonthShort(date) {
    const j = toJalali(date);
    return j ? JALALI_MONTHS_SHORT[j.month - 1] : "";
}

patch(CalendarController.prototype, {
    async setDate(move) {
        const scale = this.model.scale;
        if (!isPersianLocale() || !["month", "year"].includes(scale)) {
            return super.setDate(move);
        }

        if (move === "today") {
            await this.model.load({ date: luxon.DateTime.local().startOf("day") });
            return;
        }
        if (!["next", "previous"].includes(move)) {
            return super.setDate(move);
        }

        const current = toJalali(this.model.date);
        if (!current) {
            return super.setDate(move);
        }

        const direction = move === "next" ? 1 : -1;
        let year = current.year;
        let month = current.month;
        if (scale === "month") {
            const monthIndex = year * 12 + month - 1 + direction;
            year = Math.floor(monthIndex / 12);
            month = ((monthIndex % 12) + 12) % 12 + 1;
        } else {
            year += direction;
            month = 1;
        }

        const date = toGregorianDate(year, month);
        if (!date) {
            return super.setDate(move);
        }
        await this.model.load({ date });
    },

    get currentYear() {
        if (!isPersianLocale()) {
            return super.currentYear;
        }
        const yr = toJYear(this.date);
        return formatControllerDigits(this.env, yr);
    },

    get dayHeader() {
        if (!isPersianLocale()) {
            return super.dayHeader;
        }
        const j = toJalali(this.date);
        if (!j) return super.dayHeader;
        const d = formatControllerDigits(this.env, j.day);
        const y = formatControllerDigits(this.env, j.year);
        return `${d} ${JALALI_MONTHS[j.month - 1]} ${y}`;
    },

    get weekHeader() {
        if (!isPersianLocale()) {
            return super.weekHeader;
        }
        const { rangeStart, rangeEnd } = this.model;
        const startJ = toJalali(rangeStart);
        const endJ = toJalali(rangeEnd);
        if (!startJ || !endJ) return super.weekHeader;

        const sy = formatControllerDigits(this.env, startJ.year);
        const ey = formatControllerDigits(this.env, endJ.year);
        if (startJ.year !== endJ.year) {
            return `${JALALI_MONTHS[startJ.month - 1]} ${sy} - ${JALALI_MONTHS[endJ.month - 1]} ${ey}`;
        } else if (startJ.month !== endJ.month) {
            return `${JALALI_MONTHS[startJ.month - 1]} - ${JALALI_MONTHS[endJ.month - 1]} ${sy}`;
        }
        return `${JALALI_MONTHS[startJ.month - 1]} ${sy}`;
    },

    get currentMonth() {
        if (!isPersianLocale()) {
            return super.currentMonth;
        }
        const j = toJalali(this.date);
        if (!j) return super.currentMonth;
        const y = formatControllerDigits(this.env, j.year);
        return `${JALALI_MONTHS[j.month - 1]} ${y}`;
    },

    get currentDate() {
        if (!isPersianLocale()) {
            return super.currentDate;
        }
        const meta = this.model.meta;
        const scale = meta.scale;
        if (this.env.isSmall && ["week", "month"].includes(scale)) {
            const date = meta.date || luxon.DateTime.now();
            let text = "";
            if (scale === "week") {
                const offsetFromSaturday = (date.weekday % 7 + 1) % 7;
                const startOfWeek = date.startOf("day").minus({ days: offsetFromSaturday });
                const endOfWeek = startOfWeek.plus({ days: 6 }).endOf("day");
                const startMonthName = toJMonthShort(startOfWeek);
                const endMonthName = toJMonthShort(endOfWeek);
                if (startMonthName !== endMonthName) {
                    text = `${startMonthName}-${endMonthName}`;
                } else {
                    text = toJMonthName(startOfWeek);
                }
            } else if (scale === "month") {
                text = toJMonthName(date);
            }
            const yr = formatControllerDigits(this.env, toJYear(date));
            return ` - ${text} ${yr}`;
        }
        return "";
    },
});
