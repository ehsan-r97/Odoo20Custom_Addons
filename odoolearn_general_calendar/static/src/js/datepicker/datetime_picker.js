/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { DateTimePicker, dateTimePickerProps } from "@web/core/datetime/datetime_picker";
import { t } from "@odoo/owl";

// Extend dateTimePickerProps schema to allow close callback and isPopover flag from DateTimePickerPopover
if (dateTimePickerProps) {
    if (!dateTimePickerProps.close) {
        dateTimePickerProps.close = t.function().optional();
    }
    if (!dateTimePickerProps.isPopover) {
        dateTimePickerProps.isPopover = t.boolean().optional();
    }
}
import { _t } from "@web/core/l10n/translation";
import { localization } from "@web/core/l10n/localization";
import { clamp } from "@web/core/utils/numbers";
import { isInRange } from "@web/core/l10n/dates";
import {
    JalaliDate,
    gregorianToJalali,
    jalaliToGregorian,
    getJalaliMonthLength,
    isJalaliLeapYear,
    toPersianDigits,
    toEnglishDigits,
    JALALI_MONTHS,
    JALALI_MONTHS_SHORT,
    JALALI_WEEKDAYS,
    JALALI_WEEKDAYS_SHORT,
    JALALI_SEASONS,
    isJalaliActive,
    getJalaliConfig,
} from "../jalali_utils";

const { DateTime } = luxon;

function isPersian() {
    return isJalaliActive();
}

let currentPickerDigitsMode = getJalaliConfig().digits || "persian";
export function setPickerDigitsMode(mode) {
    currentPickerDigitsMode = mode === "english" ? "english" : "persian";
}
export function formatPickerDigits(val) {
    if (val === null || val === undefined) return "";
    return currentPickerDigitsMode === "english" ? toEnglishDigits(String(val)) : toPersianDigits(val);
}

function today() {
    return DateTime.local().startOf("day");
}

function numberRange(start, end) {
    return Array.from({ length: end - start }, (_, i) => start + i);
}

function getStartOfDecade(year) {
    return Math.floor(year / 10) * 10;
}

function getStartOfCentury(year) {
    return Math.floor(year / 100) * 100;
}

function toDateItem(props) {
    return {
        isOutOfRange: false,
        isValid: true,
        extraClass: "",
        ...props,
    };
}

function toWeekItem(days, number) {
    return { days, number };
}

const GRID_COUNT = 10;
const GRID_MARGIN = 1;

const GREGORIAN_MONTHS = (typeof luxon !== "undefined" && luxon.Info?.months && luxon.Info.months("long")) || [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
];
const GREGORIAN_MONTHS_SHORT = (typeof luxon !== "undefined" && luxon.Info?.months && luxon.Info.months("short")) || [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];
const GREGORIAN_WEEKDAYS_SHORT = (typeof luxon !== "undefined" && luxon.Info?.weekdays && luxon.Info.weekdays("short")) || ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];
const GREGORIAN_WEEKDAYS_LONG = (typeof luxon !== "undefined" && luxon.Info?.weekdays && luxon.Info.weekdays("long")) || [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
];

/**
 * Precision levels for Jalali Calendar
 * Saturday to Friday RTL sequence; Friday is the only weekend/holiday.
 */
const JALALI_PRECISION_LEVELS = new Map()
    .set("days", {
        mainTitle: _t("انتخاب ماه"),
        nextTitle: _t("ماه بعد"),
        prevTitle: _t("ماه قبل"),
        step: { month: 1 },
        getTitle: (date, { additionalMonth } = {}) => {
            const jDate = new JalaliDate(date || today());
            const titles = [`${jDate.monthName} ${formatPickerDigits(jDate.year)}`];
            if (additionalMonth) {
                const next = jDate.add("month", 1);
                titles.push(`${next.monthName} ${formatPickerDigits(next.year)}`);
            }
            return titles;
        },
        getItems: (
            date,
            { additionalMonth, maxDate, minDate, showWeekNumbers, isDateValid, dayCellClass } = {}
        ) => {
            const baseJDate = new JalaliDate(date || today());
            const startDates = [baseJDate];
            if (additionalMonth) {
                startDates.push(baseJDate.add("month", 1));
            }

            return startDates.map((jStart, i) => {
                const firstDayGregorian = jStart.startOfMonth().toLuxon();
                const firstDayLuxonWeekday = firstDayGregorian.weekday; // 1-7
                const leadingDays = (firstDayLuxonWeekday + 1) % 7;

                let currentDayGregorian = firstDayGregorian.minus({ days: leadingDays });
                const weeks = [];

                for (let w = 0; w < 6; w++) {
                    const weekDayItems = [];
                    for (let d = 0; d < 7; d++) {
                        const day = currentDayGregorian;
                        const dayRange = [day, day.endOf("day")];
                        const jCurrent = new JalaliDate(day);
                        const isOutOfRange =
                            jCurrent.year !== jStart.year || jCurrent.month !== jStart.month;

                        let extraClasses = [];
                        if (dayCellClass?.(day)) {
                            extraClasses.push(dayCellClass(day));
                        }
                        // User Requirement: ONLY Friday is holiday/weekend in Iran (col index 6: Sat=0 ... Fri=6)
                        if (d === 6) {
                            extraClasses.push("o_jalali_friday");
                        }
                        if (isInRange(today(), dayRange)) {
                            extraClasses.push("o_today");
                        }

                        const dayItem = toDateItem({
                            isOutOfRange,
                            isValid: isInRange(dayRange, [minDate, maxDate]) && isDateValid?.(day) !== false,
                            label: formatPickerDigits(jCurrent.day),
                            range: dayRange,
                            extraClass: extraClasses.join(" "),
                        });

                        weekDayItems.push(dayItem);
                        currentDayGregorian = currentDayGregorian.plus({ days: 1 });
                    }

                    const midWeekJDate = new JalaliDate(weekDayItems[3]?.range?.[0] || weekDayItems[0]?.range?.[0]);
                    const weekNumFormatted = formatPickerDigits(midWeekJDate.weekOfYear);
                    weeks.push(toWeekItem(weekDayItems, weekNumFormatted));
                }

                const daysOfWeek = JALALI_WEEKDAYS_SHORT.map((shortName, idx) => [
                    shortName,
                    JALALI_WEEKDAYS[idx],
                    shortName,
                ]);

                return {
                    id: `__jalali_month__${i}`,
                    number: jStart.month,
                    daysOfWeek,
                    weeks,
                };
            });
        },
    })
    .set("months", {
        mainTitle: _t("انتخاب سال"),
        nextTitle: _t("سال بعد"),
        prevTitle: _t("سال قبل"),
        step: { year: 1 },
        getTitle: (date) => {
            const jDate = new JalaliDate(date || today());
            return `سال ${formatPickerDigits(jDate.year)}`;
        },
        getItems: (date, { maxDate, minDate } = {}) => {
            const jDate = new JalaliDate(date || today());
            return numberRange(1, 13).map((m) => {
                const jStart = new JalaliDate(jDate.year, m, 1);
                const range = [jStart.startOfMonth().toLuxon(), jStart.endOfMonth().toLuxon()];
                return toDateItem({
                    isValid: isInRange(range, [minDate, maxDate]),
                    label: JALALI_MONTHS[m - 1],
                    range,
                });
            });
        },
    })
    .set("years", {
        mainTitle: _t("انتخاب دهه"),
        nextTitle: _t("دهه بعد"),
        prevTitle: _t("دهه قبل"),
        step: { year: 10 },
        getTitle: (date) => {
            const jDate = new JalaliDate(date || today());
            const startDecade = getStartOfDecade(jDate.year);
            return `${formatPickerDigits(startDecade)} - ${formatPickerDigits(startDecade + 9)}`;
        },
        getItems: (date, { maxDate, minDate } = {}) => {
            const jDate = new JalaliDate(date || today());
            const startDecade = getStartOfDecade(jDate.year);

            return numberRange(-GRID_MARGIN, GRID_COUNT + GRID_MARGIN).map((i) => {
                const y = startDecade + i;
                const jStart = new JalaliDate(y, 1, 1);
                const range = [jStart.startOfYear().toLuxon(), jStart.endOfYear().toLuxon()];

                return toDateItem({
                    isOutOfRange: i < 0 || i >= GRID_COUNT,
                    isValid: isInRange(range, [minDate, maxDate]),
                    label: formatPickerDigits(y),
                    range,
                });
            });
        },
    })
    .set("decades", {
        mainTitle: _t("انتخاب سده"),
        nextTitle: _t("سده بعد"),
        prevTitle: _t("سده قبل"),
        step: { year: 100 },
        getTitle: (date) => {
            const jDate = new JalaliDate(date || today());
            const startCentury = getStartOfCentury(jDate.year);
            return `${formatPickerDigits(startCentury)} - ${formatPickerDigits(startCentury + 99)}`;
        },
        getItems: (date, { maxDate, minDate } = {}) => {
            const jDate = new JalaliDate(date || today());
            const startCentury = getStartOfCentury(jDate.year);

            return numberRange(-GRID_MARGIN, GRID_COUNT + GRID_MARGIN).map((i) => {
                const startDecadeYear = startCentury + i * 10;
                const jStart = new JalaliDate(startDecadeYear, 1, 1);
                const jEnd = new JalaliDate(startDecadeYear + 9, 12, 29);
                const range = [jStart.startOfYear().toLuxon(), jEnd.endOfYear().toLuxon()];

                return toDateItem({
                    isOutOfRange: i < 0 || i >= GRID_COUNT,
                    isValid: isInRange(range, [minDate, maxDate]),
                    label: formatPickerDigits(startDecadeYear),
                    range,
                });
            });
        },
    });

/**
 * Clean English Precision Levels for Gregorian Mode
 */
const GREGORIAN_EN_PRECISION_LEVELS = new Map()
    .set("days", {
        mainTitle: _t("Select Month"),
        nextTitle: _t("Next Month"),
        prevTitle: _t("Previous Month"),
        step: { month: 1 },
        getTitle: (date, { additionalMonth } = {}) => {
            const d = date || today();
            const titles = [`${GREGORIAN_MONTHS[d.month - 1]} ${toEnglishDigits(String(d.year))}`];
            if (additionalMonth) {
                const next = d.plus({ months: 1 });
                titles.push(`${GREGORIAN_MONTHS[next.month - 1]} ${toEnglishDigits(String(next.year))}`);
            }
            return titles;
        },
        getItems: (
            date,
            { additionalMonth, maxDate, minDate, showWeekNumbers, isDateValid, dayCellClass } = {}
        ) => {
            const baseDate = (date || today()).startOf("month");
            const startDates = [baseDate];
            if (additionalMonth) {
                startDates.push(baseDate.plus({ months: 1 }));
            }

            return startDates.map((start, i) => {
                const firstDayWeekday = start.weekday; // 1 Mon - 7 Sun
                const leadingDays = firstDayWeekday - 1;
                let currentDay = start.minus({ days: leadingDays });
                const weeks = [];

                for (let w = 0; w < 6; w++) {
                    const weekDayItems = [];
                    for (let d = 0; d < 7; d++) {
                        const day = currentDay;
                        const dayRange = [day, day.endOf("day")];
                        const isOutOfRange = day.month !== start.month;

                        let extraClasses = [];
                        if (dayCellClass?.(day)) {
                            extraClasses.push(dayCellClass(day));
                        }
                        if (d === 5 || d === 6) {
                            extraClasses.push("o_gregorian_weekend");
                        }
                        if (isInRange(today(), dayRange)) {
                            extraClasses.push("o_today");
                        }

                        const dayItem = toDateItem({
                            isOutOfRange,
                            isValid: isInRange(dayRange, [minDate, maxDate]) && isDateValid?.(day) !== false,
                            label: toEnglishDigits(String(day.day)),
                            range: dayRange,
                            extraClass: extraClasses.join(" "),
                        });

                        weekDayItems.push(dayItem);
                        currentDay = currentDay.plus({ days: 1 });
                    }

                    const midWeek = weekDayItems[3]?.range?.[0] || weekDayItems[0]?.range?.[0];
                    const weekNumFormatted = toEnglishDigits(String(midWeek.weekNumber));
                    weeks.push(toWeekItem(weekDayItems, weekNumFormatted));
                }

                const daysOfWeek = GREGORIAN_WEEKDAYS_SHORT.map((shortName, idx) => [
                    shortName,
                    GREGORIAN_WEEKDAYS_LONG[idx],
                    shortName,
                ]);

                return {
                    id: `__gregorian_month__${i}`,
                    number: start.month,
                    daysOfWeek,
                    weeks,
                };
            });
        },
    })
    .set("months", {
        mainTitle: _t("Select Year"),
        nextTitle: _t("Next Year"),
        prevTitle: _t("Previous Year"),
        step: { year: 1 },
        getTitle: (date) => {
            const d = date || today();
            return `Year ${toEnglishDigits(String(d.year))}`;
        },
        getItems: (date, { maxDate, minDate } = {}) => {
            const d = date || today();
            return numberRange(1, 13).map((m) => {
                const start = d.set({ month: m }).startOf("month");
                const range = [start, start.endOf("month")];
                return toDateItem({
                    isValid: isInRange(range, [minDate, maxDate]),
                    label: GREGORIAN_MONTHS_SHORT[m - 1],
                    range,
                });
            });
        },
    })
    .set("years", {
        mainTitle: _t("Select Decade"),
        nextTitle: _t("Next Decade"),
        prevTitle: _t("Previous Decade"),
        step: { year: 10 },
        getTitle: (date) => {
            const d = date || today();
            const startDecade = getStartOfDecade(d.year);
            return `${toEnglishDigits(String(startDecade))} - ${toEnglishDigits(String(startDecade + 9))}`;
        },
        getItems: (date, { maxDate, minDate } = {}) => {
            const d = date || today();
            const startDecade = getStartOfDecade(d.year);

            return numberRange(-GRID_MARGIN, GRID_COUNT + GRID_MARGIN).map((i) => {
                const y = startDecade + i;
                const start = d.set({ year: y }).startOf("year");
                const range = [start, start.endOf("year")];

                return toDateItem({
                    isOutOfRange: i < 0 || i >= GRID_COUNT,
                    isValid: isInRange(range, [minDate, maxDate]),
                    label: toEnglishDigits(String(y)),
                    range,
                });
            });
        },
    })
    .set("decades", {
        mainTitle: _t("Select Century"),
        nextTitle: _t("Next Century"),
        prevTitle: _t("Previous Century"),
        step: { year: 100 },
        getTitle: (date) => {
            const d = date || today();
            const startCentury = getStartOfCentury(d.year);
            return `${toEnglishDigits(String(startCentury))} - ${toEnglishDigits(String(startCentury + 99))}`;
        },
        getItems: (date, { maxDate, minDate } = {}) => {
            const d = date || today();
            const startCentury = getStartOfCentury(d.year);

            return numberRange(-GRID_MARGIN, GRID_COUNT + GRID_MARGIN).map((i) => {
                const startDecadeYear = startCentury + i * 10;
                const start = d.set({ year: startDecadeYear }).startOf("year");
                const end = d.set({ year: startDecadeYear + 9 }).endOf("year");
                const range = [start, end];

                return toDateItem({
                    isOutOfRange: i < 0 || i >= GRID_COUNT,
                    isValid: isInRange(range, [minDate, maxDate]),
                    label: toEnglishDigits(String(startDecadeYear)),
                    range,
                });
            });
        },
    });

patch(DateTimePicker.prototype, {
    setup() {
        super.setup();
        const service = this.env?.services?.persian_calendar;
        if (service?.config?.digits) {
            setPickerDigitsMode(service.config.digits);
        }
        this.state.pendingDate = this.selectedDate || null;
    },

    onPropsUpdated(props) {
        super.onPropsUpdated(props);
        const rawVals = Array.isArray(props.value) ? props.value : (props.value ? [props.value] : []);
        const validVals = rawVals.map((v) => (v && !v.isValid ? null : v));
        const currentVal = validVals[props.focusedDateIndex ?? 0] || validVals[0] || null;
        if (!this.state.pendingDate || (currentVal && !this.state.pendingDate.hasSame(currentVal, "day"))) {
            this.state.pendingDate = currentVal;
        }
    },

    get isPersianCalendar() {
        if (this.state.calendarMode) {
            return this.state.calendarMode === "jalali";
        }
        return isPersian();
    },

    get isPopoverPicker() {
        if (this.props.isPopover !== undefined) {
            return Boolean(this.props.isPopover);
        }
        if (typeof this.props.close === "function") {
            return true;
        }
        return false;
    },

    get isDarkMode() {
        try {
            if (typeof document !== "undefined") {
                const cookies = document.cookie || "";
                if (cookies.includes("color_scheme=dark")) {
                    return true;
                }
                const docEl = document.documentElement;
                const body = document.body;
                if (
                    docEl?.getAttribute("data-bs-theme") === "dark" ||
                    body?.getAttribute("data-bs-theme") === "dark" ||
                    docEl?.getAttribute("data-color-mode") === "dark" ||
                    body?.getAttribute("data-color-mode") === "dark" ||
                    body?.classList.contains("o_dark_mode") ||
                    body?.classList.contains("dark") ||
                    docEl?.classList.contains("dark")
                ) {
                    return true;
                }
                if (document.querySelector('link[href*="assets_web_dark"]')) {
                    return true;
                }
                if (body) {
                    const bg = window.getComputedStyle(body).backgroundColor;
                    if (bg && bg.startsWith("rgb")) {
                        const rgb = bg.match(/\d+/g);
                        if (rgb && rgb.length >= 3) {
                            const lum = 0.299 * Number(rgb[0]) + 0.587 * Number(rgb[1]) + 0.114 * Number(rgb[2]);
                            if (lum < 128) return true;
                        }
                    }
                }
            }
        } catch (_) {}
        return false;
    },

    get activeTimeIndex() {
        if (typeof this.props.focusedDateIndex === "number" && this.state.timeValues?.[this.props.focusedDateIndex]) {
            return this.props.focusedDateIndex;
        }
        return 0;
    },

    get activeTimeValue() {
        return this.state.timeValues?.[this.activeTimeIndex] || this.state.timeValues?.[0] || null;
    },

    get activeTimeLabel() {
        const isFa = this.isPersianCalendar;
        const isRange = Boolean(this.props.range || (this.state.timeValues && this.state.timeValues.length > 1));
        if (isRange) {
            if (this.activeTimeIndex === 1) {
                return isFa ? "ساعت پایان:" : "End Time:";
            } else {
                return isFa ? "ساعت شروع:" : "Start Time:";
            }
        }
        return isFa ? "ساعت:" : "Time:";
    },

    get activePrecisionLevel() {
        if (this.isPersianCalendar) {
            return JALALI_PRECISION_LEVELS.get(this.state.precision);
        }
        return GREGORIAN_EN_PRECISION_LEVELS.get(this.state.precision);
    },

    formatDigits(val) {
        if (val === null || val === undefined) return "";
        if (this.isPersianCalendar) {
            const service = this.env?.services?.persian_calendar;
            if (service && typeof service.toDigits === "function") {
                return service.toDigits(val);
            }
            return formatPickerDigits(val);
        }
        return toEnglishDigits(String(val));
    },

    get currentPickerYear() {
        const focus = this.state.focusDate || today();
        if (this.isPersianCalendar) {
            return new JalaliDate(focus).year;
        }
        return focus.year;
    },

    get currentPickerYearFormatted() {
        const y = this.currentPickerYear;
        return this.formatDigits(y);
    },

    get currentPickerMonth() {
        const focus = this.state.focusDate || today();
        if (this.isPersianCalendar) {
            return new JalaliDate(focus).month;
        }
        return focus.month;
    },

    get currentPickerMonthName() {
        const focus = this.state.focusDate || today();
        if (this.isPersianCalendar) {
            return new JalaliDate(focus).monthName;
        }
        return GREGORIAN_MONTHS[focus.month - 1];
    },

    get fastMonthsList() {
        if (this.isPersianCalendar) {
            return JALALI_MONTHS.map((name, idx) => ({
                number: idx + 1,
                name,
            }));
        }
        return GREGORIAN_MONTHS_SHORT.map((name, idx) => ({
            number: idx + 1,
            name,
        }));
    },

    get fastYearsMatrix() {
        const y = this.currentPickerYear;
        const start =
            this.state.fastDecadeStart !== null && this.state.fastDecadeStart !== undefined
                ? this.state.fastDecadeStart
                : Math.floor(y / 12) * 12;
        return Array.from({ length: 12 }, (_, i) => start + i);
    },

    get fastYearsMatrixRangeLabel() {
        const y = this.currentPickerYear;
        const start =
            this.state.fastDecadeStart !== null && this.state.fastDecadeStart !== undefined
                ? this.state.fastDecadeStart
                : Math.floor(y / 12) * 12;
        return `${this.formatDigits(start)} - ${this.formatDigits(start + 11)}`;
    },

    get selectedDate() {
        const vals = typeof this.values === "function" ? this.values() : this.values;
        const index = this.props.focusedDateIndex ?? 0;
        return vals?.[index] || vals?.[0] || null;
    },

    get currentStagedDate() {
        return this.state.pendingDate || this.selectedDate || this.state.focusDate || today();
    },

    get isCurrentSelectionToday() {
        const target = this.currentStagedDate;
        return target.hasSame(today(), "day");
    },

    formatJalaliDateFull(d) {
        if (!d) return "";
        const j = new JalaliDate(d);
        const jsWeekday = d.toJSDate().getDay();
        const jalaliWeekdayIdx = (jsWeekday + 1) % 7;
        const weekdayName = JALALI_WEEKDAYS[jalaliWeekdayIdx];
        return `${weekdayName}، ${this.formatDigits(j.day)} ${j.monthName} ${this.formatDigits(j.year)}`;
    },

    formatGregorianDateFull(d) {
        if (!d) return "";
        const jsDate = d.toJSDate();
        const weekdaysEn = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
        const weekday = weekdaysEn[jsDate.getDay()];
        const day = toEnglishDigits(String(jsDate.getDate()));
        const month = GREGORIAN_MONTHS[jsDate.getMonth()];
        const year = toEnglishDigits(String(jsDate.getFullYear()));
        return `${weekday}, ${day} ${month} ${year}`;
    },

    isSelectedDate({ range }) {
        if (this.isPersianCalendar && this.state.pendingDate) {
            return isInRange(this.state.pendingDate, range);
        }
        return this.values().some((value) => isInRange(value, range));
    },

    getActiveRangeInfo(itemInfo) {
        if (this.isPersianCalendar) {
            // Enforce clean single-date selection: no confusing ribbons or range drags
            const isSelected = this.isSelectedDate(itemInfo);
            return {
                isSelected,
                isSelectStart: false,
                isSelectEnd: false,
                isHighlighted: false,
            };
        }
        return super.getActiveRangeInfo(itemInfo);
    },

    get footerPrimaryDateString() {
        const target = this.currentStagedDate;
        const isToday = this.isCurrentSelectionToday;
        if (this.isPersianCalendar) {
            const prefix = isToday ? "امروز: " : "انتخاب‌شده: ";
            return `${prefix}${this.formatJalaliDateFull(target)}`;
        } else {
            const prefix = isToday ? "Today: " : "Selected: ";
            return `${prefix}${this.formatGregorianDateFull(target)}`;
        }
    },

    get showSecondaryDate() {
        const cfg = this.env?.services?.persian_calendar?.config;
        return cfg ? Boolean(cfg.show_gregorian) : true;
    },

    get footerSecondaryDateString() {
        if (!this.showSecondaryDate) {
            return "";
        }
        const target = this.currentStagedDate;
        if (this.isPersianCalendar) {
            return `معادل میلادی: ${this.formatGregorianDateFull(target)}`;
        } else {
            return `معادل شمسی: ${this.formatJalaliDateFull(target)}`;
        }
    },

    setCalendarMode(mode) {
        this.state.calendarMode = mode;
        this.state.showFastJump = false;
        this.state.showPresets = false;
        this.state.fastDecadeStart = null;
    },

    get todayJalaliFullString() {
        const now = new JalaliDate(today());
        const jsWeekday = today().toJSDate().getDay();
        const jalaliWeekdayIdx = (jsWeekday + 1) % 7;
        const weekdayName = JALALI_WEEKDAYS[jalaliWeekdayIdx];
        return `${weekdayName}، ${this.formatDigits(now.day)} ${now.monthName} ${this.formatDigits(now.year)}`;
    },

    get todayGregorianFullString() {
        const jsDate = today().toJSDate();
        const weekdaysEn = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
        const monthsEn = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
        const weekday = weekdaysEn[jsDate.getDay()];
        const day = toEnglishDigits(String(jsDate.getDate()));
        const month = monthsEn[jsDate.getMonth()];
        const year = toEnglishDigits(String(jsDate.getFullYear()));
        return `${weekday}, ${day} ${month} ${year}`;
    },

    toggleCalendarMode(ev) {
        ev?.preventDefault?.();
        ev?.stopPropagation?.();
        const current = this.isPersianCalendar;
        this.setCalendarMode(current ? "gregorian" : "jalali");
    },

    openMonthSelector(ev) {
        ev?.preventDefault?.();
        ev?.stopPropagation?.();
        this.state.fastJumpTab = "months";
        this.state.showFastJump = true;
        this.state.showPresets = false;
    },

    openYearSelector(ev) {
        ev?.preventDefault?.();
        ev?.stopPropagation?.();
        this.state.fastJumpTab = "years";
        this.state.fastDecadeStart = Math.floor(this.currentPickerYear / 12) * 12;
        this.state.showFastJump = true;
        this.state.showPresets = false;
    },

    toggleFastJump(ev) {
        ev?.preventDefault?.();
        ev?.stopPropagation?.();
        this.state.showFastJump = !this.state.showFastJump;
        if (this.state.showFastJump) {
            this.state.showPresets = false;
            if (!this.state.fastJumpTab) {
                this.state.fastJumpTab = "months";
            }
        }
    },

    togglePresets(ev) {
        ev?.preventDefault?.();
        ev?.stopPropagation?.();
        this.state.showPresets = !this.state.showPresets;
        if (this.state.showPresets) {
            this.state.showFastJump = false;
        }
    },

    selectFastMonth(monthNumber) {
        if (this.isPersianCalendar) {
            const current = new JalaliDate(this.state.focusDate || today());
            const maxDays = getJalaliMonthLength(current.year, monthNumber);
            const day = Math.min(current.day, maxDays);
            const updated = new JalaliDate(current.year, monthNumber, day);
            this.state.focusDate = updated.toLuxon();
            if (this.state.pendingDate) {
                const pj = new JalaliDate(this.state.pendingDate);
                const pMaxDays = getJalaliMonthLength(pj.year, monthNumber);
                const pDay = Math.min(pj.day, pMaxDays);
                this.state.pendingDate = new JalaliDate(pj.year, monthNumber, pDay).toLuxon();
            }
        } else {
            const current = this.state.focusDate || today();
            this.state.focusDate = current.set({ month: monthNumber });
            if (this.state.pendingDate) {
                this.state.pendingDate = this.state.pendingDate.set({ month: monthNumber });
            }
        }
        this.state.precision = "days";
        this.state.showFastJump = false;
    },

    selectFastYear(yearNumber) {
        if (this.isPersianCalendar) {
            const current = new JalaliDate(this.state.focusDate || today());
            const maxDays = getJalaliMonthLength(yearNumber, current.month);
            const day = Math.min(current.day, maxDays);
            const updated = new JalaliDate(yearNumber, current.month, day);
            this.state.focusDate = updated.toLuxon();
            if (this.state.pendingDate) {
                const pj = new JalaliDate(this.state.pendingDate);
                const pMaxDays = getJalaliMonthLength(yearNumber, pj.month);
                const pDay = Math.min(pj.day, pMaxDays);
                this.state.pendingDate = new JalaliDate(yearNumber, pj.month, pDay).toLuxon();
            }
        } else {
            const current = this.state.focusDate || today();
            this.state.focusDate = current.set({ year: yearNumber });
            if (this.state.pendingDate) {
                this.state.pendingDate = this.state.pendingDate.set({ year: yearNumber });
            }
        }
        this.state.precision = "days";
        this.state.showFastJump = false;
    },

    stepFastDecade(delta) {
        const y = this.currentPickerYear;
        const currentStart =
            this.state.fastDecadeStart !== null && this.state.fastDecadeStart !== undefined
                ? this.state.fastDecadeStart
                : Math.floor(y / 12) * 12;
        this.state.fastDecadeStart = currentStart + delta;
    },

    applyPreset(presetKey) {
        const nowLuxon = today();
        let targetStart = null;

        if (this.isPersianCalendar) {
            const jNow = new JalaliDate(nowLuxon);
            switch (presetKey) {
                case "today":
                    targetStart = nowLuxon;
                    break;
                case "yesterday":
                    targetStart = nowLuxon.minus({ days: 1 });
                    break;
                case "start_of_week": {
                    const jsWeekday = nowLuxon.toJSDate().getDay();
                    const leadingDays = (jsWeekday + 1) % 7;
                    targetStart = nowLuxon.minus({ days: leadingDays });
                    break;
                }
                case "start_of_month":
                    targetStart = jNow.startOfMonth().toLuxon();
                    break;
                case "start_of_year":
                    targetStart = jNow.startOfYear().toLuxon();
                    break;
            }
        } else {
            switch (presetKey) {
                case "today":
                    targetStart = nowLuxon;
                    break;
                case "yesterday":
                    targetStart = nowLuxon.minus({ days: 1 });
                    break;
                case "start_of_week":
                    targetStart = nowLuxon.startOf("week");
                    break;
                case "start_of_month":
                    targetStart = nowLuxon.startOf("month");
                    break;
                case "start_of_year":
                    targetStart = nowLuxon.startOf("year");
                    break;
            }
        }

        if (targetStart) {
            this.state.focusDate = targetStart;
            this.state.precision = "days";
            this.state.showPresets = false;
            this.state.showFastJump = false;

            this.safeSelectDate(targetStart, "date");
        }
    },

    safeSelectDate(date, unit = "date") {
        if (!date) {
            return false;
        }
        if (typeof this.minDate === "function" && typeof this.maxDate === "function") {
            const min = this.minDate();
            const max = this.maxDate();
            if ((min && date < min.startOf("day")) || (max && date > max.endOf("day"))) {
                return false;
            }
        }
        if (typeof this.props.isDateValid === "function" && !this.props.isDateValid(date)) {
            return false;
        }
        if (this.props.onSelect) {
            if (this.props.range) {
                this.props.onSelect([date, date.endOf("day")]);
            } else {
                this.props.onSelect(date, unit);
            }
            return true;
        }
        return false;
    },

    clearDate(ev) {
        ev?.preventDefault?.();
        ev?.stopPropagation?.();
        this.state.pendingDate = null;
        if (this.props.onReset) {
            this.props.onReset();
        } else if (this.props.onSelect) {
            this.props.onSelect(false, "date");
        }
        this.closePicker();
    },

    goToToday(ev) {
        ev?.preventDefault?.();
        ev?.stopPropagation?.();
        const now = today();
        this.state.focusDate = now;
        this.state.precision = "days";
        this.state.showFastJump = false;
        this.state.showPresets = false;
        if (this.isPersianCalendar) {
            if (!this.isPopoverPicker) {
                this.validateAndSelect(now, this.props.focusedDateIndex ?? 0, "date");
                return;
            }
            if (this.state.pendingDate && this.state.pendingDate.hasSame(now, "day")) {
                this.applySelection();
                return;
            }
            this.state.pendingDate = now;
        } else {
            this.safeSelectDate(now, "date");
        }
    },

    applySelection(ev) {
        ev?.preventDefault?.();
        ev?.stopPropagation?.();
        const target = this.currentStagedDate;
        const valueIndex = this.props.focusedDateIndex ?? 0;
        const unit = this.props.type === "datetime" ? "datetime" : "date";
        const isValid = this.validateAndSelect(target, valueIndex, unit);
        if (isValid !== false) {
            this.closePicker();
        }
    },

    closePicker() {
        if (typeof this.props.close === "function") {
            this.props.close();
            return;
        }
        try {
            const rootEl = document.querySelector(".o_datetime_picker");
            const popoverEl = rootEl?.closest?.(".o_popover") || document.querySelector(".o_popover");
            if (popoverEl) {
                popoverEl.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true }));
            }
        } catch {}
    },

    onKeyDown(ev) {
        const { key } = ev;
        if (key === "Escape") {
            if (this.state.showFastJump || this.state.showPresets) {
                ev.preventDefault();
                ev.stopPropagation();
                this.state.showFastJump = false;
                this.state.showPresets = false;
            }
            return;
        }

        if (this.state.showFastJump || this.state.showPresets) {
            return;
        }

        const currentFocus = this.state.focusDate || today();
        let handled = false;

        if (this.isPersianCalendar) {
            if (key === "ArrowLeft") {
                this.state.focusDate = currentFocus.plus({ days: 1 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "ArrowRight") {
                this.state.focusDate = currentFocus.minus({ days: 1 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "ArrowUp") {
                this.state.focusDate = currentFocus.minus({ days: 7 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "ArrowDown") {
                this.state.focusDate = currentFocus.plus({ days: 7 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "PageUp") {
                const jDate = new JalaliDate(currentFocus).subtract("month", 1);
                this.state.focusDate = jDate.toLuxon();
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "PageDown") {
                const jDate = new JalaliDate(currentFocus).add("month", 1);
                this.state.focusDate = jDate.toLuxon();
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            }
        } else {
            if (key === "ArrowLeft") {
                this.state.focusDate = currentFocus.minus({ days: 1 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "ArrowRight") {
                this.state.focusDate = currentFocus.plus({ days: 1 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "ArrowUp") {
                this.state.focusDate = currentFocus.minus({ days: 7 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "ArrowDown") {
                this.state.focusDate = currentFocus.plus({ days: 7 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "PageUp") {
                this.state.focusDate = currentFocus.minus({ months: 1 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            } else if (key === "PageDown") {
                this.state.focusDate = currentFocus.plus({ months: 1 });
                this.state.pendingDate = this.state.focusDate;
                handled = true;
            }
        }

        if (key === "Enter") {
            if (this.isPopoverPicker) {
                this.applySelection();
            } else {
                this.validateAndSelect(this.state.focusDate || today(), this.props.focusedDateIndex ?? 0, "date");
            }
            handled = true;
        }

        if (handled) {
            ev.preventDefault();
            ev.stopPropagation();
        }
    },

    validateAndSelect(value, valueIndex, unit) {
        if (!this.props.onSelect) {
            return false;
        }

        const currentVals = this.values();
        const result = [...currentVals];
        result[valueIndex] = value;

        if (this.props.type === "datetime") {
            const timeVal = this.state.timeValues?.[valueIndex];
            if (timeVal) {
                const { hour, minute, second } = timeVal;
                result[valueIndex] = result[valueIndex].set({ hour, minute, second: second || 0 });
            }
        }

        // Symmetrical range safety & single-day leave/event synchronization:
        if (this.isPersianCalendar && result.length === 2) {
            if (valueIndex === 0 && result[0]) {
                // User requirement: When selecting START date (valueIndex === 0),
                // End date ALWAYS defaults to that SAME DAY (1 day / 1 hour duration).
                // Multi-day selection only occurs when the user explicitly picks End date (valueIndex === 1).
                if (this.props.type === "datetime") {
                    let diffHours = 1;
                    if (currentVals[0] && currentVals[1] && currentVals[1] > currentVals[0]) {
                        const prevHours = currentVals[1].diff(currentVals[0], "hours").hours;
                        if (prevHours > 0 && prevHours <= 12) {
                            diffHours = prevHours;
                        }
                    }
                    result[1] = result[0].plus({ hours: diffHours });
                } else {
                    // Date mode (hr.leave or allday calendar event): exact same day -> 1 day duration
                    result[1] = result[0];
                }
            } else if (valueIndex === 1 && result[1]) {
                // User requirement: When selecting END date (valueIndex === 1),
                // the user explicitly extends to multiple days.
                // If End date is earlier than Start date, clamp Start date to End date.
                if (result[0] && result[1] < result[0]) {
                    if (this.props.type === "datetime") {
                        result[0] = result[0].set({ year: value.year, month: value.month, day: value.day });
                        if (result[1] < result[0]) {
                            result[0] = result[1].minus({ hours: 1 });
                        }
                    } else {
                        result[0] = result[1];
                    }
                }
            }
        }

        if (!isInRange(result[valueIndex], [this.minDate(), this.maxDate()])) {
            return false;
        }
        this.props.onSelect(result.length === 2 ? result : result[0], unit);
        return true;
    },

    next(ev) {
        ev.preventDefault();
        const { step } = this.activePrecisionLevel;
        const stepName = Object.keys(step)[0];
        const stepValue = step[stepName];

        if (this.isPersianCalendar) {
            const jDate = new JalaliDate(this.state.focusDate || today()).add(stepName, stepValue);
            this.state.focusDate = this.clamp(jDate.toLuxon());
        } else {
            this.state.focusDate = this.clamp((this.state.focusDate || today()).plus(step));
        }
    },

    previous(ev) {
        ev.preventDefault();
        const { step } = this.activePrecisionLevel;
        const stepName = Object.keys(step)[0];
        const stepValue = step[stepName];

        if (this.isPersianCalendar) {
            const jDate = new JalaliDate(this.state.focusDate || today()).subtract(stepName, stepValue);
            this.state.focusDate = this.clamp(jDate.toLuxon());
        } else {
            this.state.focusDate = this.clamp((this.state.focusDate || today()).minus(step));
        }
    },

    adjustFocus(values, focusedDateIndex, minDate = this.minDate(), maxDate = this.maxDate()) {
        if (!this.shouldAdjustFocusDate && this.state.focusDate) {
            return;
        }

        const dateToFocus =
            values[focusedDateIndex] || values[focusedDateIndex === 1 ? 0 : 1] || today();

        this.shouldAdjustFocusDate = false;

        if (this.isPersianCalendar) {
            const jDate = new JalaliDate(dateToFocus);
            let startOfPeriod;
            if (this.state.precision === "years" || this.state.precision === "decades") {
                startOfPeriod = jDate.startOfYear().toLuxon();
            } else {
                startOfPeriod = jDate.startOfMonth().toLuxon();
            }
            this.state.focusDate = this.clamp(startOfPeriod, minDate, maxDate);
        } else {
            this.state.focusDate = this.clamp(dateToFocus.startOf("month"), minDate, maxDate);
        }
    },

    zoomOrSelect(dateItem) {
        if (!dateItem.isValid) {
            return;
        }
        if (this.zoomIn(dateItem.range[0])) {
            return;
        }

        const [value] = dateItem.range;

        if (this.isPersianCalendar) {
            if (dateItem.isOutOfRange) {
                const jDate = new JalaliDate(value);
                this.state.focusDate = this.clamp(jDate.startOfMonth().toLuxon());
            }

            // In inline navigation (like Calendar sidebar mini-calendar), clicking immediately navigates!
            if (!this.isPopoverPicker) {
                const valueIndex = this.props.focusedDateIndex ?? 0;
                this.validateAndSelect(value, valueIndex, "date");
                return;
            }

            // In popovers, clicking the exact same day that was already pending (or double-clicks) applies immediately
            if (this.state.pendingDate && this.state.pendingDate.hasSame(value, "day")) {
                this.applySelection();
                return;
            }

            // Stage this date: highlight cell and update footer card in real-time
            this.state.pendingDate = value;
            this.state.focusDate = value;
            return;
        }

        const valueIndex = this.props.focusedDateIndex;
        const isValid = this.validateAndSelect(value, valueIndex, "date");
        this.shouldAdjustFocusDate = isValid && !this.props.range;
    },
});
