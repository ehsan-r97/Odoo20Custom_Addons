/** @odoo-module **/

import { CalendarCommonRenderer } from "@web/views/calendar/calendar_common/calendar_common_renderer";
import { localization } from "@web/core/l10n/localization";
import { patch } from "@web/core/utils/patch";
import {
    gregorianToJalali,
    toPersianDigits,
    formatCompanyDigits,
    isJalaliActive,
    JALALI_MONTHS,
} from "./jalali_utils";

const PERSIAN_WEEKEND_DAYS = [5]; // Friday

function isPersianLocale() {
    return isJalaliActive();
}

function toJalali(dt) {
    if (!dt) return null;
    const j = gregorianToJalali(dt.year, dt.month, dt.day);
    return { year: j.jy, month: j.jm, day: j.jd };
}

function toCalendarDateTime(date) {
    return luxon.DateTime.fromJSDate(date);
}

function isOutsideJalaliMonth(date, model) {
    const isoDate = toCalendarDateTime(date).toISODate();
    return isoDate < model.rangeStart.toISODate() || isoDate > model.rangeEnd.toISODate();
}

function isJalaliToday(date) {
    const cell = toJalali(date);
    const today = toJalali(luxon.DateTime.local());
    return Boolean(
        cell &&
        today &&
        cell.year === today.year &&
        cell.month === today.month &&
        cell.day === today.day
    );
}

function getJalaliMonthRenderRange(model) {
    const monthStart = model.rangeStart.startOf("day");
    const monthEnd = model.rangeEnd.startOf("day");
    const firstDayOfWeek = model.firstDayOfWeek;
    const leadingDays = (monthStart.weekday - firstDayOfWeek + 7) % 7;
    const trailingDays = (firstDayOfWeek + 6 - monthEnd.weekday + 7) % 7;

    return {
        start: monthStart.minus({ days: leadingDays }),
        end: monthEnd.plus({ days: trailingDays + 1 }),
    };
}

patch(CalendarCommonRenderer.prototype, {
    get options() {
        const options = super.options;
        if (!isPersianLocale()) {
            return options;
        }

        const hidePersianWeekend = this.props.model.scale !== "day" && !this.props.isWeekendVisible;
        const persianOptions = {
            ...options,
            weekends: true,
            hiddenDays: hidePersianWeekend ? PERSIAN_WEEKEND_DAYS : [],
            slotLabelContent: (arg) => {
                const service = this.env?.services?.persian_calendar;
                const formatted = service && typeof service.toDigits === "function"
                    ? service.toDigits(arg.text)
                    : toPersianDigits(arg.text);
                return {
                    html: `<span class="fc-timegrid-slot-label-cushion">${formatted}</span>`,
                };
            },
        };

        if (this.props.model.scale === "month") {
            const range = getJalaliMonthRenderRange(this.props.model);
            return {
                ...persianOptions,
                initialDate: this.props.model.rangeStart.toISODate(),
                initialView: "odoolearnJalaliMonth",
                views: {
                    ...(persianOptions.views || {}),
                    odoolearnJalaliMonth: { type: "dayGrid" },
                },
                visibleRange: {
                    start: range.start.toISODate(),
                    end: range.end.toISODate(),
                },
                dayCellContent: (info) => this.jalaliDayCellContent(info),
                dayCellDidMount: (info) => this.onJalaliDayCellDidMount(info),
                fixedWeekCount: false,
                showNonCurrentDates: true,
            };
        }

        return persianOptions;
    },

    getDayCellClassNames(info) {
        let classes = [...super.getDayCellClassNames(info)];
        if (!isPersianLocale()) {
            return classes;
        }

        const date = toCalendarDateTime(info.date);
        if (["week", "month"].includes(this.props.model.scale)) {
            if ([6, 7].includes(date.weekday)) {
                classes = classes.filter((className) => className !== "o_calendar_disabled");
            }
            if (date.weekday === 5 && !classes.includes("o_calendar_disabled")) {
                classes.push("o_calendar_disabled");
            }
        }

        if (this.props.model.scale !== "month") {
            return classes;
        }

        const outside = isOutsideJalaliMonth(info.date, this.props.model);
        if (outside) {
            classes.push("fc-day-other", "o_jalali_month_outside");
        } else {
            classes.push("o_jalali_month_inside");
            if (isJalaliToday(date)) {
                classes.push("o_jalali_today");
            }
        }
        return classes;
    },

    jalaliDayCellContent(info) {
        const jDate = toJalali(toCalendarDateTime(info.date));
        if (!jDate) {
            return info.dayNumberText;
        }
        const service = this.env?.services?.persian_calendar;
        const day = service && typeof service.toDigits === "function"
            ? service.toDigits(jDate.day)
            : formatCompanyDigits(jDate.day);
        if (jDate.day !== 1) {
            return { html: day };
        }
        return {
            html: `${day}<br/><span class="o_jalali_month_name">${JALALI_MONTHS[jDate.month - 1]}</span>`,
        };
    },

    onJalaliDayCellDidMount(info) {
        const date = toCalendarDateTime(info.date);
        const jDate = toJalali(date);
        const outside = isOutsideJalaliMonth(info.date, this.props.model);
        const isToday = isJalaliToday(date);

        info.el.classList.toggle("fc-day-other", outside);
        info.el.classList.toggle("o_jalali_month_outside", outside);
        info.el.classList.toggle("o_jalali_month_inside", !outside);
        info.el.classList.toggle("fc-day-today", isToday);
        info.el.classList.toggle("o_jalali_today", isToday && !outside);

        const dayNumber = info.el.querySelector(".fc-daygrid-day-number");
        dayNumber?.classList.toggle("fc-daygrid-month-start", jDate?.day === 1);
    },

    headerTemplateProps(date) {
        const props = super.headerTemplateProps(date);
        if (!isPersianLocale()) {
            return props;
        }

        const scale = this.props.model.scale;
        const options = scale === "month" ? { zone: "UTC" } : {};
        const dt = luxon.DateTime.fromJSDate(date, options);
        const jDate = toJalali(dt);
        const jDay = jDate?.day;

        const service = this.env?.services?.persian_calendar;
        const formattedDay = jDay != null
            ? (service && typeof service.toDigits === "function"
                ? service.toDigits(jDay)
                : toPersianDigits(jDay))
            : props.day;

        return jDay != null ? { ...props, day: formattedDay } : props;
    },

    fcEventToRecord(event, forceAllDay = false) {
        const res = super.fcEventToRecord(event, forceAllDay);
        if (isPersianLocale() && res.start && res.end) {
            // FullCalendar month view or allday selections:
            // A single-clicked day has end = start + 1 day because FullCalendar's end date is exclusive [start, end[.
            // In Odoo, date ranges are inclusive [start, end].
            // To ensure clicking a single day defaults to that EXACT same day (1 day / 1 hour duration):
            if (this.props.model?.scale === "month" || res.isAllDay) {
                const diffDays = Math.round(res.end.diff(res.start, "days").days);
                if (diffDays <= 1) {
                    res.end = res.start;
                }
            }
        }
        return res;
    },
});
