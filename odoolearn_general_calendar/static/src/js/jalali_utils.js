/** @odoo-module **/

import { localization } from "@web/core/l10n/localization";
import { user } from "@web/core/user";

/**
 * Unified Jalali (Solar Hijri) Engine for Odoo 20
 * High-performance, mathematical astronomical algorithm without external dependencies.
 */

export const JALALI_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد",
    "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر",
    "دی", "بهمن", "اسفند",
];

export const JALALI_MONTHS_SHORT = [
    "فرو", "ارد", "خرد",
    "تیر", "مرد", "شهر",
    "مهر", "آبا", "آذر",
    "دی", "بهم", "اسف",
];

export const JALALI_WEEKDAYS = [
    "شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنج‌شنبه", "جمعه",
];

export const JALALI_WEEKDAYS_SHORT = ["ش", "ی", "د", "س", "چ", "پ", "ج"];

export const JALALI_SEASONS = ["بهار", "تابستان", "پاییز", "زمستان"];

const PERSIAN_DIGIT_MAP = {
    "0": "۰", "1": "۱", "2": "۲", "3": "۳", "4": "۴",
    "5": "۵", "6": "۶", "7": "۷", "8": "۸", "9": "۹",
    "٠": "۰", "١": "۱", "٢": "۲", "٣": "۳", "٤": "۴",
    "٥": "۵", "٦": "۶", "٧": "۷", "٨": "۸", "٩": "۹",
};

const ENGLISH_DIGIT_MAP = {
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
};

/**
 * Converts English and Arabic digits to Persian digits.
 */
export function toPersianDigits(value) {
    if (value === null || value === undefined) return "";
    return String(value).replace(/[0-9\u0660-\u0669]/g, (d) => PERSIAN_DIGIT_MAP[d] || d);
}

/**
 * Converts Persian and Arabic digits to standard ASCII English digits.
 */
export function toEnglishDigits(value) {
    if (value === null || value === undefined) return "";
    return String(value).replace(/[\u06F0-\u06F9\u0660-\u0669]/g, (d) => ENGLISH_DIGIT_MAP[d] || d);
}

export function leftPad(number, targetLength = 2) {
    let output = String(number === null || number === undefined ? "" : number);
    while (output.length < targetLength) {
        output = "0" + output;
    }
    return output;
}

/**
 * Gregorian to Jalali (Solar Hijri) conversion algorithm.
 * Accurate across centuries.
 */
export function gregorianToJalali(gy, gm, gd) {
    gy = parseInt(gy, 10);
    gm = parseInt(gm, 10);
    gd = parseInt(gd, 10);

    const g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
    let gy2 = gy > 1600 ? gy - 1600 : gy - 621;
    let jy = gy > 1600 ? 979 : 0;

    let days =
        365 * gy2 +
        Math.floor((gy2 + 3) / 4) -
        Math.floor((gy2 + 99) / 100) +
        Math.floor((gy2 + 399) / 400) -
        80 +
        gd +
        g_d_m[gm - 1];

    if (gm > 2 && ((gy % 4 === 0 && gy % 100 !== 0) || gy % 400 === 0)) {
        days += 1;
    }

    jy += 33 * Math.floor(days / 12053);
    days %= 12053;
    jy += 4 * Math.floor(days / 1461);
    days %= 1461;

    if (days > 365) {
        jy += Math.floor((days - 1) / 365);
        days = (days - 1) % 365;
    }

    const jm = days < 186 ? Math.floor(days / 31) + 1 : Math.floor((days - 186) / 30) + 7;
    const jd = days < 186 ? (days % 31) + 1 : ((days - 186) % 30) + 1;

    return { jy, jm, jd };
}

/**
 * Raw arithmetic Jalali to Gregorian conversion (used internally and by leap year detection).
 */
export function rawJalaliToGregorian(jy, jm, jd) {
    jy = parseInt(jy, 10) + 1595;
    jm = parseInt(jm, 10);
    jd = parseInt(jd, 10);

    let days =
        -355668 +
        365 * jy +
        Math.floor(jy / 33) * 8 +
        Math.floor(((jy % 33) + 3) / 4) +
        jd;

    if (jm < 7) {
        days += (jm - 1) * 31;
    } else {
        days += (jm - 7) * 30 + 186;
    }

    let gy = 400 * Math.floor(days / 146097);
    days %= 146097;

    if (days > 36524) {
        gy += 100 * Math.floor((days - 1) / 36524);
        days = (days - 1) % 36524;
        if (days >= 365) days += 1;
    }

    gy += 4 * Math.floor(days / 1461);
    days %= 1461;

    if (days > 365) {
        gy += Math.floor((days - 1) / 365);
        days = (days - 1) % 365;
    }

    let gd = days + 1;
    const isLeap = (gy % 4 === 0 && gy % 100 !== 0) || gy % 400 === 0;
    const sal_a = [0, 31, isLeap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    let gm = 1;

    while (gm <= 12 && gd > sal_a[gm]) {
        gd -= sal_a[gm];
        gm += 1;
    }

    return { gy, gm, gd };
}

/**
 * Check if a Jalali year is a leap year.
 */
export function isJalaliLeapYear(jy) {
    const g1 = rawJalaliToGregorian(jy, 1, 1);
    const g2 = rawJalaliToGregorian(jy + 1, 1, 1);
    const d1 = new Date(Date.UTC(g1.gy, g1.gm - 1, g1.gd));
    const d2 = new Date(Date.UTC(g2.gy, g2.gm - 1, g2.gd));
    return Math.round((d2 - d1) / (1000 * 60 * 60 * 24)) === 366;
}

/**
 * Get the exact number of days in a Jalali month.
 */
export function getJalaliMonthLength(jy, jm) {
    if (jm <= 6) return 31;
    if (jm <= 11) return 30;
    return isJalaliLeapYear(jy) ? 30 : 29;
}

/**
 * Strict validator for Jalali dates.
 * Disallows invalid dates like 1404/07/31 (Mehr only has 30 days)
 * or 1404/12/30 (Esfand has 29 days in a non-leap year).
 * Strictly checks numeric format, preventing permissive parseInt issues (e.g. '1405abc').
 */
export function isValidJalaliDate(jy, jm, jd) {
    if (typeof jy === "string" && !/^\s*\d+\s*$/.test(jy)) return false;
    if (typeof jm === "string" && !/^\s*\d+\s*$/.test(jm)) return false;
    if (typeof jd === "string" && !/^\s*\d+\s*$/.test(jd)) return false;
    const y = Number(jy);
    const m = Number(jm);
    const d = Number(jd);
    if (!Number.isInteger(y) || !Number.isInteger(m) || !Number.isInteger(d)) return false;
    if (y < 1200 || y > 1699) return false;
    if (m < 1 || m > 12) return false;
    const maxDays = getJalaliMonthLength(y, m);
    if (d < 1 || d > maxDays) return false;
    return true;
}

/**
 * Jalali (Solar Hijri) to Gregorian conversion algorithm.
 * Strictly validates that input is a genuine Jalali date; returns null if invalid.
 */
export function jalaliToGregorian(jy, jm, jd) {
    if (!isValidJalaliDate(jy, jm, jd)) {
        return null;
    }
    return rawJalaliToGregorian(jy, jm, jd);
}

export function jalaliQuarter(jm) {
    if (jm <= 3) return 1;
    if (jm <= 6) return 2;
    if (jm <= 9) return 3;
    return 4;
}

/**
 * User Requirement: Under NO circumstances display holidays other than Fridays.
 * All non-Friday holiday dictionaries are disabled; only Friday is the official weekend/holiday.
 */
export function getHolidayInfo(jy, jm, jd) {
    if (!isValidJalaliDate(jy, jm, jd)) {
        return { isHoliday: false, isWeekend: false, title: "" };
    }
    const g = rawJalaliToGregorian(jy, jm, jd);
    if (g) {
        const jsDate = new Date(g.gy, g.gm - 1, g.gd);
        if (jsDate.getDay() === 5) {
            return { isHoliday: true, isWeekend: true, title: "جمعه" };
        }
    }
    return { isHoliday: false, isWeekend: false, title: "" };
}

/**
 * Parse an arbitrary input string to extract Jalali parts or null.
 * Anchored strictly to prevent partial matches or silent month overflows.
 * Fully supports optional time component and validates hour (0-23), minute (0-59), second (0-59).
 */
export function parseJalaliParts(input) {
    if (!input || typeof input !== "string") return null;
    const normalized = toEnglishDigits(input.trim());

    // Format: YYYY/MM/DD or YYYY-MM-DD with optional time HH:mm:ss
    const matches = normalized.match(/^\s*(\d{4})[/-](\d{1,2})[/-](\d{1,2})(?:[\sT]+(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?\s*$/);
    if (matches) {
        const y = parseInt(matches[1], 10);
        const m = parseInt(matches[2], 10);
        const d = parseInt(matches[3], 10);
        if (isValidJalaliDate(y, m, d)) {
            let hour = 0;
            let minute = 0;
            let second = 0;
            if (matches[4] !== undefined && matches[5] !== undefined) {
                hour = parseInt(matches[4], 10);
                minute = parseInt(matches[5], 10);
                second = matches[6] !== undefined ? parseInt(matches[6], 10) : 0;
                if (hour < 0 || hour > 23 || minute < 0 || minute > 59 || second < 0 || second > 59) {
                    return null;
                }
            }
            return { year: y, month: m, day: d, hour, minute, second };
        }
        return null;
    }

    // Compact format: YYYYMMDD
    const compactMatches = normalized.match(/^\s*(\d{4})(\d{2})(\d{2})\s*$/);
    if (compactMatches) {
        const y = parseInt(compactMatches[1], 10);
        const m = parseInt(compactMatches[2], 10);
        const d = parseInt(compactMatches[3], 10);
        if (isValidJalaliDate(y, m, d)) {
            return { year: y, month: m, day: d, hour: 0, minute: 0, second: 0 };
        }
    }

    return null;
}

export function isPersianLocale() {
    try {
        const conf = window.odoo?.__session_info__?.jalali_calendar;
        if (conf && conf.enabled === false) {
            return false;
        }
        if (conf && conf.enabled === true) {
            return true;
        }
    } catch {}
    try {
        const code = String(localization?.code || "").toLowerCase();
        if (code.startsWith("fa")) return true;
    } catch {}
    try {
        const lang = String(user?.lang || "").toLowerCase();
        if (lang.startsWith("fa")) return true;
    } catch {}
    try {
        const luxonLocale = String(luxon?.Settings?.defaultLocale || "").toLowerCase();
        if (luxonLocale.startsWith("fa")) return true;
    } catch {}
    try {
        const htmlLang = String(document?.documentElement?.lang || "").toLowerCase();
        if (htmlLang.startsWith("fa")) return true;
    } catch {}
    try {
        if (document?.dir === "rtl" || document?.documentElement?.dir === "rtl") return true;
    } catch {}
    return true;
}

export function isJalaliActive() {
    return isPersianLocale();
}

export function getJalaliConfig() {
    const defaultConf = { enabled: true, digits: "persian", show_gregorian: true };
    try {
        return window.odoo?.__session_info__?.jalali_calendar || defaultConf;
    } catch {
        return defaultConf;
    }
}

export function formatCompanyDigits(str) {
    if (str === null || str === undefined) return "";
    const conf = getJalaliConfig();
    return conf.digits === "english" ? toEnglishDigits(String(str)) : toPersianDigits(String(str));
}

/**
 * JalaliDate Wrapper Class
 * Provides intuitive, fluent manipulation for Jalali dates.
 */
export class JalaliDate {
    constructor(arg1, arg2, arg3, hour = 0, minute = 0, second = 0) {
        if (arg1 instanceof JalaliDate) {
            this.jy = arg1.jy;
            this.jm = arg1.jm;
            this.jd = arg1.jd;
            this.hour = arg1.hour;
            this.minute = arg1.minute;
            this.second = arg1.second;
        } else if (arg1 && typeof arg1 === "object" && "year" in arg1 && "month" in arg1 && "day" in arg1) {
            // Luxon DateTime or Date-like object
            const g = gregorianToJalali(arg1.year, arg1.month, arg1.day);
            this.jy = g.jy;
            this.jm = g.jm;
            this.jd = g.jd;
            this.hour = arg1.hour || 0;
            this.minute = arg1.minute || 0;
            this.second = arg1.second || 0;
        } else if (arg1 instanceof Date) {
            const g = gregorianToJalali(arg1.getFullYear(), arg1.getMonth() + 1, arg1.getDate());
            this.jy = g.jy;
            this.jm = g.jm;
            this.jd = g.jd;
            this.hour = arg1.getHours();
            this.minute = arg1.getMinutes();
            this.second = arg1.getSeconds();
        } else if (typeof arg1 === "number" && typeof arg2 === "number") {
            this.jy = arg1;
            this.jm = arg2;
            this.jd = arg3 || 1;
            this.hour = hour || 0;
            this.minute = minute || 0;
            this.second = second || 0;
            this.isValid = isValidJalaliDate(this.jy, this.jm, this.jd);
        } else {
            // Default to current local time
            const now = new Date();
            const g = gregorianToJalali(now.getFullYear(), now.getMonth() + 1, now.getDate());
            this.jy = g.jy;
            this.jm = g.jm;
            this.jd = g.jd;
            this.hour = now.getHours();
            this.minute = now.getMinutes();
            this.second = now.getSeconds();
            this.isValid = true;
        }
    }

    get year() {
        return this.jy;
    }
    set year(val) {
        this.jy = val;
        this.isValid = isValidJalaliDate(this.jy, this.jm, this.jd);
    }
    get month() {
        return this.jm;
    }
    set month(val) {
        this.jm = val;
        this.isValid = isValidJalaliDate(this.jy, this.jm, this.jd);
    }
    get day() {
        return this.jd;
    }
    set day(val) {
        this.jd = val;
        this.isValid = isValidJalaliDate(this.jy, this.jm, this.jd);
    }

    get monthName() {
        return (this.jm >= 1 && this.jm <= 12) ? JALALI_MONTHS[this.jm - 1] : "";
    }

    get isLeap() {
        return isJalaliLeapYear(this.jy);
    }

    get daysInMonth() {
        return getJalaliMonthLength(this.jy, this.jm);
    }

    get dayOfYear() {
        let doy = this.jd;
        if (this.jm <= 6) {
            doy += (this.jm - 1) * 31;
        } else {
            doy += 6 * 31 + (this.jm - 7) * 30;
        }
        return doy;
    }

    get weekOfYear() {
        const farvardin1 = new JalaliDate(this.jy, 1, 1);
        const jsDate = farvardin1.toJSDate();
        if (!jsDate) return 1;
        const jsWeekday = jsDate.getDay(); // 0 Sunday, 6 Saturday
        const farvardin1JalaliWeekday = (jsWeekday + 1) % 7; // 0 Saturday, ..., 6 Friday
        return Math.floor((this.dayOfYear - 1 + farvardin1JalaliWeekday) / 7) + 1;
    }

    /**
     * User Constraint: Only Friday is holiday/weekend.
     */
    get holiday() {
        return getHolidayInfo(this.jy, this.jm, this.jd);
    }

    get isHoliday() {
        return this.holiday.isHoliday;
    }

    toGregorian() {
        if (this.isValid === false || !isValidJalaliDate(this.jy, this.jm, this.jd)) {
            return null;
        }
        return rawJalaliToGregorian(this.jy, this.jm, this.jd);
    }

    toJSDate() {
        const g = this.toGregorian();
        if (!g) return null;
        return new Date(g.gy, g.gm - 1, g.gd, this.hour, this.minute, this.second);
    }

    toLuxon() {
        const g = this.toGregorian();
        if (!g) return null;
        return luxon.DateTime.local(g.gy, g.gm, g.gd, this.hour, this.minute, this.second);
    }

    startOfMonth() {
        return new JalaliDate(this.jy, this.jm, 1, 0, 0, 0);
    }

    endOfMonth() {
        return new JalaliDate(this.jy, this.jm, this.daysInMonth, 23, 59, 59);
    }

    startOfYear() {
        return new JalaliDate(this.jy, 1, 1, 0, 0, 0);
    }

    endOfYear() {
        const endDay = isJalaliLeapYear(this.jy) ? 30 : 29;
        return new JalaliDate(this.jy, 12, endDay, 23, 59, 59);
    }

    add(unit, amount) {
        if (unit === "month" || unit === "months") {
            let totalMonths = this.jy * 12 + this.jm - 1 + amount;
            let newYear = Math.floor(totalMonths / 12);
            let newMonth = ((totalMonths % 12) + 12) % 12 + 1;
            let maxDay = getJalaliMonthLength(newYear, newMonth);
            let newDay = Math.min(this.jd, maxDay);
            return new JalaliDate(newYear, newMonth, newDay, this.hour, this.minute, this.second);
        } else if (unit === "year" || unit === "years") {
            let newYear = this.jy + amount;
            let maxDay = getJalaliMonthLength(newYear, this.jm);
            let newDay = Math.min(this.jd, maxDay);
            return new JalaliDate(newYear, this.jm, newDay, this.hour, this.minute, this.second);
        } else if (unit === "day" || unit === "days") {
            const dt = this.toLuxon().plus({ days: amount });
            return new JalaliDate(dt);
        }
        return this;
    }

    subtract(unit, amount) {
        return this.add(unit, -amount);
    }

    format(pattern = "YYYY/MM/DD", usePersianDigits = false) {
        let result = pattern;
        result = result.replace(/YYYY/g, String(this.jy));
        result = result.replace(/YY/g, String(this.jy).slice(-2));
        result = result.replace(/MMMM/g, this.monthName);
        result = result.replace(/MMM/g, this.monthName);
        result = result.replace(/MM/g, leftPad(this.jm, 2));
        result = result.replace(/M/g, String(this.jm));
        result = result.replace(/DD/g, leftPad(this.jd, 2));
        result = result.replace(/D/g, String(this.jd));
        result = result.replace(/HH/g, leftPad(this.hour, 2));
        result = result.replace(/mm/g, leftPad(this.minute, 2));
        result = result.replace(/ss/g, leftPad(this.second, 2));

        if (usePersianDigits) {
            return toPersianDigits(result);
        }
        return result;
    }
}
