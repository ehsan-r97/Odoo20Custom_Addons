/** @odoo-module **/

import { localization } from "@web/core/l10n/localization";
import {
    gregorianToJalali,
    jalaliToGregorian,
    toEnglishDigits,
    toPersianDigits,
    formatCompanyDigits,
    isJalaliActive,
    parseJalaliParts,
    JALALI_MONTHS,
    JALALI_WEEKDAYS,
    JALALI_SEASONS,
    jalaliQuarter,
    leftPad,
} from "./jalali_utils";

function isPersianLocale(locale) {
    if (!isJalaliActive()) return false;
    return true;
}

function getEffectiveLocale(dt, opts) {
    try {
        // 1. Explicit locale option passed in call
        if (opts && opts.locale) {
            return opts.locale;
        }
        // 2. Odoo user localization code (authoritative in Odoo Web Client)
        const odooCode = localization?.code;
        if (odooCode) {
            return odooCode;
        }
        // 3. Luxon default locale setting
        const defaultLocale = luxon?.Settings?.defaultLocale;
        if (defaultLocale) {
            return defaultLocale;
        }
        // 4. DateTime instance internal locale fallback
        return (dt && dt.loc && dt.loc.locale) || "";
    } catch {
        return "";
    }
}

function replaceTokens(formatStr, jDate) {
    let result = "";
    let i = 0;
    while (i < formatStr.length) {
        const ch = formatStr[i];

        // Quoted strings pass through
        if (ch === "'") {
            let j = i + 1;
            result += "'";
            while (j < formatStr.length && formatStr[j] !== "'") {
                result += formatStr[j];
                j++;
            }
            if (j < formatStr.length) {
                result += "'";
                j++;
            }
            i = j;
            continue;
        }

        // Collect run of same character
        let run = ch;
        let j = i + 1;
        while (j < formatStr.length && formatStr[j] === ch) {
            run += formatStr[j];
            j++;
        }

        switch (run) {
            case "yyyy":
            case "yyy":
            case "y":
            case "YYYY":
                result += "'" + String(jDate.jy) + "'";
                break;
            case "yy":
            case "YY":
                result += "'" + String(jDate.jy).slice(-2) + "'";
                break;
            case "MMMM":
            case "MMM":
            case "LLLL":
            case "LLL":
                result += "'" + JALALI_MONTHS[jDate.jm - 1] + "'";
                break;
            case "MM":
            case "LL":
                result += "'" + leftPad(jDate.jm, 2) + "'";
                break;
            case "M":
            case "L":
                result += "'" + String(jDate.jm) + "'";
                break;
            case "dd":
                result += "'" + leftPad(jDate.jd, 2) + "'";
                break;
            case "d":
                result += "'" + String(jDate.jd) + "'";
                break;
            case "DD":
            case "DDD":
                result += "'" + jDate.jd + " " + JALALI_MONTHS[jDate.jm - 1] + " " + jDate.jy + "'";
                break;
            case "QQQ":
            case "QQ":
            case "Q":
                result += "'" + JALALI_SEASONS[jalaliQuarter(jDate.jm) - 1] + "'";
                break;
            case "q":
                result += "'" + String(jalaliQuarter(jDate.jm)) + "'";
                break;
            case "qq":
                result += "'" + leftPad(jalaliQuarter(jDate.jm), 2) + "'";
                break;
            default:
                result += run;
                break;
        }
        i = j;
    }
    return result;
}

// ─── Patch luxon.DateTime.prototype.toFormat ─────────────────────────────────
const originalToFormat = luxon.DateTime.prototype.toFormat;

luxon.DateTime.prototype.toFormat = function (fmt, opts) {
    try {
        // Guard: Never intercept internal server serialization or technical ISO formats.
        // Odoo's serializeDate/serializeDateTime explicitly pass { numberingSystem: "latn" }
        // and technical ISO formats ('yyyy-MM-dd', 'yyyy-MM-dd HH:mm:ss', etc.) must remain pure Gregorian
        // for JSON-RPC, ORM cache, PostgreSQL, and FullCalendar data keys.
        if (
            (opts && opts.numberingSystem === "latn") ||
            fmt === "yyyy-MM-dd" ||
            fmt === "yyyy-MM-dd HH:mm:ss" ||
            fmt === "HH:mm:ss" ||
            fmt === "HH:mm" ||
            fmt === "yyyy-MM-dd'T'HH:mm:ss" ||
            fmt === "yyyy-MM-dd'T'HH:mm:ss.SSSZZ"
        ) {
            return originalToFormat.call(this, fmt, opts);
        }

        const effectiveLocale = getEffectiveLocale(this, opts);
        if (isPersianLocale(effectiveLocale) && fmt && typeof fmt === "string" && this.isValid) {
            const jDate = gregorianToJalali(this.year, this.month, this.day);
            const newFmt = replaceTokens(fmt, jDate);
            return originalToFormat.call(this, newFmt, opts);
        }
    } catch {
        // Fallback safely to original
    }
    return originalToFormat.call(this, fmt, opts);
};

// ─── Patch luxon.DateTime.fromFormat ─────────────────────────────────────────
const originalFromFormat = luxon.DateTime.fromFormat;

luxon.DateTime.fromFormat = function (text, fmt, opts) {
    if (
        (opts && opts.numberingSystem === "latn") ||
        fmt === "yyyy-MM-dd" ||
        fmt === "yyyy-MM-dd HH:mm:ss" ||
        fmt === "HH:mm:ss" ||
        fmt === "HH:mm" ||
        fmt === "yyyy-MM-dd'T'HH:mm:ss" ||
        fmt === "yyyy-MM-dd'T'HH:mm:ss.SSSZZ"
    ) {
        return originalFromFormat.call(this, text, fmt, opts);
    }
    if (typeof text === "string" && isJalaliActive()) {
        const jParts = parseJalaliParts(text);
        if (jParts) {
            try {
                const g = jalaliToGregorian(jParts.year, jParts.month, jParts.day);
                if (g) {
                    const normalized = toEnglishDigits(text.trim());
                    const timeMatch = normalized.match(/(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?/);
                    let hour = jParts.hour || 0;
                    let minute = jParts.minute || 0;
                    let second = jParts.second || 0;
                    if (timeMatch) {
                        hour = parseInt(timeMatch[1], 10);
                        minute = parseInt(timeMatch[2], 10);
                        second = timeMatch[3] ? parseInt(timeMatch[3], 10) : 0;
                        if (hour < 0 || hour > 23 || minute < 0 || minute > 59 || second < 0 || second > 59) {
                            return luxon.DateTime.invalid("bad time format", `Invalid time: ${timeMatch[0]}`);
                        }
                    }

                    const zone = (opts && opts.zone) || "default";
                    return luxon.DateTime.fromObject(
                        { year: g.gy, month: g.gm, day: g.gd, hour, minute, second },
                        { zone }
                    );
                }
            } catch {
                // fallback to original
            }
        }
    }
    return originalFromFormat.call(this, text, fmt, opts);
};

// ─── Patch luxon.DateTime.prototype.toLocaleString ───────────────────────────
const originalToLocaleString = luxon.DateTime.prototype.toLocaleString;

luxon.DateTime.prototype.toLocaleString = function (formatOpts, opts) {
    try {
        const effectiveLocale = getEffectiveLocale(this, opts);
        if (isPersianLocale(effectiveLocale) && this.isValid) {
            const j = gregorianToJalali(this.year, this.month, this.day);
            const fo = formatOpts || {};

            if (typeof fo !== "object") {
                return originalToLocaleString.call(this, formatOpts, opts);
            }

            const parts = [];

            // Localized Weekday (using Luxon's timezone-aware this.weekday, 1=Mon..7=Sun)
            if (fo.weekday) {
                const jIdx = (this.weekday + 1) % 7;
                const wName = JALALI_WEEKDAYS[jIdx];
                parts.push(fo.weekday === "short" || fo.weekday === "narrow" ? wName.slice(0, 2) : wName);
            }

            // Quarter
            if (fo.quarter) {
                const q = jalaliQuarter(j.jm);
                parts.push(JALALI_SEASONS[q - 1]);
            }

            // Day
            if (fo.day) {
                parts.push(fo.day === "2-digit" ? leftPad(j.jd, 2) : String(j.jd));
            }

            // Month
            if (fo.month) {
                if (fo.month === "2-digit") {
                    parts.push(leftPad(j.jm, 2));
                } else if (fo.month === "numeric") {
                    parts.push(String(j.jm));
                } else {
                    parts.push(JALALI_MONTHS[j.jm - 1]);
                }
            }

            // Year
            if (fo.year) {
                parts.push(fo.year === "2-digit" ? String(j.jy).slice(-2) : String(j.jy));
            }

            // Time tokens
            const timeParts = [];
            if (fo.hour) {
                timeParts.push(fo.hour === "2-digit" ? leftPad(this.hour, 2) : String(this.hour));
            }
            if (fo.minute) {
                timeParts.push(leftPad(this.minute, 2));
            }
            if (fo.second) {
                timeParts.push(leftPad(this.second, 2));
            }

            if (timeParts.length) {
                const timeStr = timeParts.join(":");
                if (parts.length) {
                    parts.push("، ساعت " + timeStr);
                } else {
                    parts.push(timeStr);
                }
            }

            if (parts.length) {
                return parts.join(" ");
            }
        }
    } catch {}
    return originalToLocaleString.call(this, formatOpts, opts);
};
