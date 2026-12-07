/** @odoo-module **/

import { toEnglishDigits, parseJalaliParts, jalaliToGregorian, isJalaliActive } from "../jalali_utils";
import * as dates from "@web/core/l10n/dates";

/**
 * Patch date parsing to seamlessly recognize Jalali input
 * even when entered manually into date inputs across forms, wizards, and list inline edits.
 * Strict validation: invalid Jalali dates return false directly and never fall back to Gregorian parser.
 */
const originalParseDateTime = dates.parseDateTime;
const originalParseDate = dates.parseDate;

dates.parseDateTime = function (value, options = {}) {
    if (typeof value === "string" && isJalaliActive()) {
        const normalized = toEnglishDigits(value.trim());
        const isJalaliPattern =
            /^\s*(1[2-6]\d{2})[/-](\d{1,2})[/-](\d{1,2})(?:\s+(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?\s*$/.test(normalized) ||
            /^\s*(1[2-6]\d{2})(\d{2})(\d{2})\s*$/.test(normalized);

        if (isJalaliPattern) {
            const jParts = parseJalaliParts(normalized);
            if (!jParts) {
                return false;
            }
            const g = jalaliToGregorian(jParts.year, jParts.month, jParts.day);
            if (!g) {
                return false;
            }
            const timeMatch = normalized.match(/(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?/);
            let hour = jParts.hour || 0;
            let minute = jParts.minute || 0;
            let second = jParts.second || 0;
            if (timeMatch) {
                hour = parseInt(timeMatch[1], 10);
                minute = parseInt(timeMatch[2], 10);
                second = timeMatch[3] ? parseInt(timeMatch[3], 10) : 0;
                if (hour < 0 || hour > 23 || minute < 0 || minute > 59 || second < 0 || second > 59) {
                    return false;
                }
            }
            const zone = options.tz || "default";

            return luxon.DateTime.fromObject(
                { year: g.gy, month: g.gm, day: g.gd, hour, minute, second },
                { zone }
            );
        }
    }
    return originalParseDateTime.call(this, value, options);
};

dates.parseDate = function (value, options = {}) {
    if (typeof value === "string" && isJalaliActive()) {
        const parsed = dates.parseDateTime(value, options);
        return parsed && parsed.startOf("day");
    }
    return originalParseDate.call(this, value, options);
};
