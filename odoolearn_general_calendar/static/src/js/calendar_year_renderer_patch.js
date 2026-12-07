/** @odoo-module **/

import { localization } from "@web/core/l10n/localization";
import { patch } from "@web/core/utils/patch";
import { useCalendarPopover } from "@web/views/calendar/hooks/calendar_popover_hook";
import { useFullCalendar } from "@web/views/calendar/hooks/full_calendar_hook";
import { CalendarYearRenderer } from "@web/views/calendar/calendar_year/calendar_year_renderer";
import { onMounted, onPatched, signal } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import {
    gregorianToJalali,
    jalaliToGregorian,
    getJalaliMonthLength,
    toPersianDigits,
    formatCompanyDigits,
    isJalaliActive,
    JALALI_MONTHS,
} from "./jalali_utils";

const PERSIAN_WEEKEND_DAYS = [5];
const PERSIAN_WEEKDAYS = ["ش", "ی", "د", "س", "چ", "پ", "ج"];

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

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function isSameDay(a, b) {
    return a && b && a.hasSame(b, "day");
}

function getJalaliYear(date) {
    const j = toJalali(date);
    return j ? j.year : null;
}

function getMonthNumber(monthName) {
    const month = JALALI_MONTHS.indexOf(monthName) + 1;
    return month || null;
}

patch(CalendarYearRenderer.prototype, {
    setup() {
        if (!isPersianLocale()) {
            return super.setup();
        }

        this.months = JALALI_MONTHS;
        this.fcs = {};
        this.fcRefs = {};
        for (const month of this.months) {
            this.fcRefs[month] = signal.ref();
            // Provide a safe callable mock for any caller iterating this.fcs
            this.fcs[month] = () => ({
                unselect: () => {},
                render: () => {},
                destroy: () => {},
            });
        }
        this.popover = useCalendarPopover(this.constructor.components.Popover);
        this.rootRef = signal.ref();
        this.uiService = useService("ui");

        onMounted(() => {
            this.renderPersianMonths();
            this.updateSize();
        });
        onPatched(() => {
            this.renderPersianMonths();
            this.updateSize();
        });
    },

    unselect() {
        if (!isPersianLocale()) {
            return super.unselect();
        }
        this.clearPersianRangeSelection();
    },

    getRootEl() {
        if (!this.rootRef) {
            return null;
        }
        return typeof this.rootRef === "function" ? this.rootRef() : this.rootRef.el;
    },

    updateSize() {
        const rootEl = this.getRootEl();
        if (rootEl) {
            const height = window.innerHeight - rootEl.getBoundingClientRect().top;
            rootEl.style.height = `${height}px`;
        }
    },

    get options() {
        const options = super.options;
        if (!isPersianLocale()) {
            return options;
        }

        const hidePersianWeekend = !this.props.isWeekendVisible;
        return {
            ...options,
            weekends: true,
            hiddenDays: hidePersianWeekend ? PERSIAN_WEEKEND_DAYS : [],
            titleFormat: () => "",
        };
    },

    getDateWithMonth(month) {
        if (!isPersianLocale()) {
            return super.getDateWithMonth(month);
        }

        const year = getJalaliYear(this.props.model.date);
        const monthNumber = getMonthNumber(month);
        const start = year && monthNumber ? jalaliToLuxon(year, monthNumber, 1) : null;
        return start ? start.toISO() : super.getDateWithMonth(month);
    },

    getOptionsForMonth(month) {
        if (!isPersianLocale()) {
            return super.getOptionsForMonth(month);
        }

        const year = getJalaliYear(this.props.model.date);
        const monthNumber = getMonthNumber(month);
        const start = year && monthNumber ? jalaliToLuxon(year, monthNumber, 1) : null;
        return {
            ...this.options,
            initialDate: start ? start.toISO() : this.getDateWithMonth(month),
            titleFormat: () => month,
        };
    },

    renderPersianMonths() {
        if (!isPersianLocale()) {
            return;
        }

        const year = getJalaliYear(this.props.model.date);
        const rootEl = this.getRootEl();
        if (!year || !rootEl) {
            return;
        }

        const yearView = rootEl.querySelector(".fc-dayGridYear-view");
        if (yearView) {
            yearView.classList.add("o_jalali_year_view");
        }

        for (const monthName of this.months) {
            const monthNumber = getMonthNumber(monthName);
            const refEl = typeof this.fcRefs[monthName] === "function" ? this.fcRefs[monthName]() : this.fcRefs[monthName]?.el;
            const container = refEl || rootEl.querySelector(
                `[data-ref='fullCalendar-${monthName}'], [t-ref='fullCalendar-${monthName}']`
            );
            const monthEl = container || rootEl.querySelectorAll(".fc-month")[monthNumber - 1];
            if (!monthEl) {
                continue;
            }
            monthEl.innerHTML = this.getPersianMonthHtml(year, monthNumber, monthName);
            this.bindPersianMonthEvents(monthEl);
        }
    },

    formatDayNumber(day) {
        const service = this.env?.services?.persian_calendar;
        if (service && typeof service.toDigits === "function") {
            return service.toDigits(day);
        }
        return formatCompanyDigits(day);
    },

    getPersianMonthHtml(year, month, monthName) {
        const firstDate = jalaliToLuxon(year, month, 1);
        if (!firstDate) {
            return "";
        }

        const hideFriday = !this.props.isWeekendVisible;
        const visibleWeekdays = hideFriday
            ? PERSIAN_WEEKDAYS.filter((_, idx) => idx !== 6)
            : PERSIAN_WEEKDAYS;
        const numCols = visibleWeekdays.length; // 6 or 7

        const today = luxon.DateTime.local().startOf("day");
        const monthLength = getJalaliMonthLength(year, month);
        const rawFirstOffset = (firstDate.weekday + 1) % 7;
        const firstOffset = hideFriday ? (rawFirstOffset % 6) : rawFirstOffset;

        const cells = [];
        for (let i = 0; i < firstOffset; i++) {
            const classes = ["fc-day", "fc-daygrid-day", "fc-disabled-day", "o_jalali_empty_day"];
            if (!hideFriday && cells.length % numCols === 6) {
                classes.push("o_jalali_weekend_day");
            }
            cells.push(
                `<td class='${classes.join(" ")}'>` +
                    "<div class='fc-daygrid-day-frame'></div>" +
                    "</td>"
            );
        }
        for (let day = 1; day <= monthLength; day++) {
            const date = jalaliToLuxon(year, month, day);
            if (hideFriday && date.weekday === 5) {
                continue;
            }
            const classes = ["fc-day", "fc-daygrid-day", "o_jalali_year_day"];
            if (isSameDay(date, today)) {
                classes.push("fc-day-today");
            }
            if (this.hasRecordOnDate(date)) {
                classes.push("fc-has-event");
            }
            if (date.weekday === 5) {
                classes.push("o_jalali_weekend_day");
            }
            cells.push(
                `<td class='${classes.join(" ")}' data-date='${date.toISODate()}' tabindex='0' role='gridcell' aria-label='${this.formatDayNumber(day)} ${JALALI_MONTHS[month - 1]} ${formatCompanyDigits(year)}'>` +
                    "<div class='fc-daygrid-day-frame'>" +
                    "<div class='fc-daygrid-day-top'>" +
                    `<a class='fc-daygrid-day-number'>${this.formatDayNumber(day)}</a>` +
                    "</div>" +
                    "</div>" +
                    "</td>"
            );
        }
        while (cells.length % numCols !== 0) {
            const classes = ["fc-day", "fc-daygrid-day", "fc-disabled-day", "o_jalali_empty_day"];
            if (!hideFriday && cells.length % numCols === 6) {
                classes.push("o_jalali_weekend_day");
            }
            cells.push(
                `<td class='${classes.join(" ")}'>` +
                    "<div class='fc-daygrid-day-frame'></div>" +
                    "</td>"
            );
        }

        const rows = [];
        for (let i = 0; i < cells.length; i += numCols) {
            rows.push(`<tr>${cells.slice(i, i + numCols).join("")}</tr>`);
        }

        return `
            <div class="fc-header-toolbar fc-toolbar">
                <div class="fc-toolbar-chunk"><h2>${escapeHtml(monthName)}</h2></div>
            </div>
            <div class="fc-view-harness fc-view-harness-passive">
                <div class="fc-dayGridMonth-view fc-view">
                    <table class="fc-scrollgrid" style="table-layout: fixed !important; width: 100% !important; border-collapse: separate !important; border-spacing: 2.5px !important; border: 0 !important; padding: 0.5rem 0.5rem 0.65rem 0.5rem !important; direction: rtl !important; box-sizing: border-box !important;">
                        <colgroup>
                            ${visibleWeekdays.map(() => `<col style="width: calc(100% / ${numCols}) !important;" />`).join("")}
                        </colgroup>
                        <thead>
                            <tr>${visibleWeekdays.map((d, index) => {
                                const isFriday = !hideFriday && index === 6;
                                const bgStyle = isFriday
                                    ? "background: linear-gradient(135deg, #be123c 0%, #e11d48 100%) !important; box-shadow: 0 1px 4px rgba(225, 29, 72, 0.35) !important;"
                                    : "background: linear-gradient(135deg, #1e40af 0%, #2563eb 100%) !important; box-shadow: 0 1px 3px rgba(37, 99, 235, 0.2) !important;";
                                const thStyle = `display: table-cell !important; width: calc(100% / ${numCols}) !important; max-width: calc(100% / ${numCols}) !important; padding: 0.25rem 0 !important; border: 0 !important; border-radius: 6px !important; text-align: center !important; vertical-align: middle !important; color: #ffffff !important; box-sizing: border-box !important; ${bgStyle}`;
                                const spanStyle = "display: flex !important; align-items: center !important; justify-content: center !important; width: 100% !important; min-height: 1.45rem !important; font-size: 0.85rem !important; font-weight: 700 !important; color: #ffffff !important; background: transparent !important;";
                                return `<th class="fc-day-header${isFriday ? " o_jalali_weekend_header" : ""}" data-weekday="${escapeHtml(d)}" style="${thStyle}"><span class="o_jalali_weekday_label" style="${spanStyle}">${escapeHtml(d)}</span></th>`;
                            }).join("")}</tr>
                        </thead>
                        <tbody>${rows.join("")}</tbody>
                    </table>
                </div>
            </div>
        `;
    },

    hasRecordOnDate(date) {
        const d = date.startOf("day");
        return Object.values(this.props.model.records).some((record) => {
            if (!record.start || !record.end) return false;
            const start = record.start.startOf("day");
            const rawEnd = (record.isAllDay || record.end.diff(record.end.startOf("day")).milliseconds === 0) && record.end > record.start
                ? record.end.minus({ milliseconds: 1 })
                : record.end;
            const end = rawEnd.endOf("day");
            return d >= start && d <= end;
        });
    },

    bindPersianMonthEvents(monthEl) {
        for (const dayEl of monthEl.querySelectorAll(".o_jalali_year_day[data-date]")) {
            dayEl.addEventListener("pointerdown", (event) => {
                if (event.button !== 0) {
                    return;
                }
                event.preventDefault();
                this.startPersianRangeSelection(dayEl);
            });
            dayEl.addEventListener("pointerenter", () => {
                this.extendPersianRangeSelection(dayEl);
            });
            dayEl.addEventListener("keydown", (event) => {
                if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    this.clearPersianRangeSelection();
                    this.startPersianRangeSelection(dayEl);
                    this.finishPersianRangeSelection();
                }
            });
        }
    },

    startPersianRangeSelection(dayEl) {
        this.clearPersianRangeSelection();
        this.jalaliRangeSelection = {
            start: dayEl.dataset.date,
            end: dayEl.dataset.date,
            startEl: dayEl,
            moved: false,
        };
        this.paintPersianRangeSelection();

        const finish = async () => {
            window.removeEventListener("pointercancel", cancel);
            const selection = this.jalaliRangeSelection;
            if (!selection) {
                return;
            }

            const startStr = selection.start <= selection.end ? selection.start : selection.end;
            const inclusiveEndStr = selection.start <= selection.end ? selection.end : selection.start;
            const moved = selection.moved;
            const startEl = selection.startEl;
            this.clearPersianRangeSelection();

            if (moved && this.props.model.canCreate) {
                const endStr = luxon.DateTime.fromISO(inclusiveEndStr)
                    .plus({ days: 1 })
                    .toISODate();
                await this.onSelect({ startStr, endStr });
            } else {
                this.onDateClick({
                    dateStr: selection.start,
                    dayEl: startEl,
                });
            }
        };
        const cancel = () => {
            window.removeEventListener("pointerup", finish);
            this.clearPersianRangeSelection();
        };
        window.addEventListener("pointerup", finish, { once: true });
        window.addEventListener("pointercancel", cancel, { once: true });
    },

    extendPersianRangeSelection(dayEl) {
        const selection = this.jalaliRangeSelection;
        if (!selection) {
            return;
        }
        selection.end = dayEl.dataset.date;
        selection.moved = selection.end !== selection.start;
        this.paintPersianRangeSelection();
    },

    paintPersianRangeSelection() {
        const selection = this.jalaliRangeSelection;
        const rootEl = this.getRootEl();
        if (!selection || !rootEl) {
            return;
        }
        const start = selection.start <= selection.end ? selection.start : selection.end;
        const end = selection.start <= selection.end ? selection.end : selection.start;
        for (const dayEl of rootEl.querySelectorAll(".o_jalali_year_day[data-date]")) {
            const date = dayEl.dataset.date;
            dayEl.classList.toggle("o_jalali_range_selected", date >= start && date <= end);
            dayEl.classList.toggle("o_jalali_range_start", date === start);
            dayEl.classList.toggle("o_jalali_range_end", date === end);
        }
    },

    clearPersianRangeSelection() {
        const rootEl = this.getRootEl();
        if (rootEl) {
            for (const dayEl of rootEl.querySelectorAll(
                ".o_jalali_range_selected, .o_jalali_range_start, .o_jalali_range_end"
            )) {
                dayEl.classList.remove(
                    "o_jalali_range_selected",
                    "o_jalali_range_start",
                    "o_jalali_range_end"
                );
            }
        }
        this.jalaliRangeSelection = null;
    },
});
