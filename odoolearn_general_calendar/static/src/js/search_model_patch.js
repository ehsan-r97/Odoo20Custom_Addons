/** @odoo-module **/

import { Domain } from "@web/core/domain";
import { serializeDate, serializeDateTime } from "@web/core/l10n/dates";
import { patch } from "@web/core/utils/patch";
import { SearchModel } from "@web/search/search_model";
import * as datesUtils from "@web/search/utils/dates";
import { user } from "@web/core/user";
import {
    gregorianToJalali,
    rawJalaliToGregorian,
    formatCompanyDigits,
    isJalaliActive,
    JALALI_MONTHS,
    JALALI_SEASONS,
} from "./jalali_utils";

const { QUARTERS, QUARTER_OPTIONS, RELATIVE_FILTER_OPTIONS } = datesUtils;

const QUARTER_IDS = {
    first_quarter: 1,
    second_quarter: 2,
    third_quarter: 3,
    fourth_quarter: 4,
};

function toJalali(date) {
    if (!date) return null;
    const j = gregorianToJalali(date.year, date.month, date.day);
    return { year: j.jy, month: j.jm, day: j.jd };
}

function jalaliToLuxon(year, month, day = 1) {
    const g = rawJalaliToGregorian(year, month, day);
    const zone = (user && user.tz) || "Asia/Tehran";
    return luxon.DateTime.fromObject(
        { year: g.gy, month: g.gm, day: g.gd, hour: 0, minute: 0, second: 0, millisecond: 0 },
        { zone }
    );
}

function parseGeneratorOffset(generatorId, unit) {
    if (generatorId === unit) {
        return 0;
    }
    const match = String(generatorId).match(new RegExp(`^${unit}([+-])(\\d+)$`));
    if (!match) {
        return null;
    }
    return Number(match[2]) * (match[1] === "+" ? 1 : -1);
}

function shiftJalaliMonth(year, month, offset) {
    const absoluteMonth = year * 12 + (month - 1) + offset;
    return {
        year: Math.floor(absoluteMonth / 12),
        month: ((absoluteMonth % 12) + 12) % 12 + 1,
    };
}

function getPeriodBounds(year, period, reference) {
    let start;
    let endExclusive;
    let desc;

    if (period.type === "month") {
        const shifted = shiftJalaliMonth(reference.year, reference.month, period.monthOffset);
        const startMonth = shifted.month;
        const startYear = year !== undefined && year !== null ? year : shifted.year;
        let nextYear = startYear;
        let nextMonth = startMonth + 1;
        if (nextMonth > 12) {
            nextYear += 1;
            nextMonth = 1;
        }
        start = jalaliToLuxon(startYear, startMonth, 1);
        endExclusive = jalaliToLuxon(nextYear, nextMonth, 1);
        desc = `${JALALI_MONTHS[startMonth - 1]} ${formatCompanyDigits(startYear)}`;
    } else if (period.type === "quarter") {
        const startMonth = (period.quarter - 1) * 3 + 1;
        let nextYear = year;
        let nextMonth = startMonth + 3;
        if (nextMonth > 12) {
            nextYear += 1;
            nextMonth -= 12;
        }
        start = jalaliToLuxon(year, startMonth, 1);
        endExclusive = jalaliToLuxon(nextYear, nextMonth, 1);
        desc = `${JALALI_SEASONS[period.quarter - 1]} ${formatCompanyDigits(year)}`;
    } else {
        start = jalaliToLuxon(year, 1, 1);
        endExclusive = jalaliToLuxon(year + 1, 1, 1);
        desc = formatCompanyDigits(year);
    }

    return { start, endExclusive, desc };
}

function buildSpanDomain(fieldName, fieldType, endFieldName, endFieldType, leftDate, rightDate) {
    const serialize = (date, type) =>
        type === "date" ? serializeDate(date) : serializeDateTime(date);
    if (endFieldName) {
        return new Domain([
            "&",
            [fieldName, "<=", serialize(rightDate, fieldType)],
            "|",
            [endFieldName, ">=", serialize(leftDate, endFieldType)],
            "&",
            [endFieldName, "=", false],
            [fieldName, ">=", serialize(leftDate, fieldType)],
        ]);
    }
    return new Domain([
        "&",
        [fieldName, ">=", serialize(leftDate, fieldType)],
        [fieldName, "<=", serialize(rightDate, fieldType)],
    ]);
}

export function constructJalaliDateDomain(referenceMoment, searchItem, generatorIds) {
    const ids = Array.from(generatorIds || []);
    if (!ids.length || ids.some((id) => String(id).startsWith("custom"))) {
        return null;
    }
    const reference = toJalali(referenceMoment) || toJalali(luxon.DateTime.now());
    if (!reference) {
        return null;
    }

    let yearOffsets = ids
        .map((id) => parseGeneratorOffset(id, "year"))
        .filter((offset) => offset !== null);
    if (!yearOffsets.length) {
        const monthId = ids.find((id) => parseGeneratorOffset(id, "month") !== null);
        if (monthId) {
            const mOffset = parseGeneratorOffset(monthId, "month");
            const target = shiftJalaliMonth(reference.year, reference.month, mOffset);
            yearOffsets = [target.year - reference.year];
        } else {
            yearOffsets = [0];
        }
    }

    const periods = [];
    for (const id of ids) {
        const monthOffset = parseGeneratorOffset(id, "month");
        if (monthOffset !== null) {
            periods.push({ type: "month", monthOffset });
            continue;
        }
        if (QUARTER_IDS[id]) {
            periods.push({ type: "quarter", quarter: QUARTER_IDS[id] });
        }
    }
    if (!periods.length) {
        periods.push({ type: "year" });
    }

    const ranges = [];
    for (const yearOffset of yearOffsets) {
        const year = reference.year + yearOffset;
        for (const period of periods) {
            const { start, endExclusive, desc } = getPeriodBounds(year, period, reference);
            const rightDate = endExclusive.minus({ milliseconds: 1 });
            const domain = buildSpanDomain(
                searchItem.fieldName,
                searchItem.fieldType,
                searchItem.endFieldName,
                searchItem.endFieldType,
                start,
                rightDate
            );
            ranges.push({
                description: desc,
                domain,
            });
        }
    }

    let domain = Domain.combine(ranges.map((range) => range.domain), "OR");
    domain = Domain.and([domain, searchItem.domain]);
    return {
        domain,
        description: ranges.map((range) => range.description).join("/"),
    };
}

function setPersianQuarterLabels() {
    if (!isJalaliActive()) {
        return;
    }
    for (let quarter = 1; quarter <= 4; quarter++) {
        if (QUARTERS[quarter]) {
            QUARTERS[quarter].description = JALALI_SEASONS[quarter - 1];
        }
    }
    for (const [id, quarter] of Object.entries(QUARTER_IDS)) {
        if (QUARTER_OPTIONS[id]) {
            QUARTER_OPTIONS[id].description = JALALI_SEASONS[quarter - 1];
        }
    }
    if (RELATIVE_FILTER_OPTIONS) {
        if (RELATIVE_FILTER_OPTIONS.today) RELATIVE_FILTER_OPTIONS.today.description = "امروز";
        if (RELATIVE_FILTER_OPTIONS.this_week) RELATIVE_FILTER_OPTIONS.this_week.description = "این هفته";
        if (RELATIVE_FILTER_OPTIONS.this_month) RELATIVE_FILTER_OPTIONS.this_month.description = "این ماه";
        if (RELATIVE_FILTER_OPTIONS.this_quarter) RELATIVE_FILTER_OPTIONS.this_quarter.description = "این فصل";
        if (RELATIVE_FILTER_OPTIONS.this_year) RELATIVE_FILTER_OPTIONS.this_year.description = "امسال";
    }
}

// Intercept datesUtils.constructDateDomain directly
const originalConstructDateDomain = datesUtils.constructDateDomain;
datesUtils.constructDateDomain = function (referenceMoment, searchItem, selectedOptionIds) {
    if (isJalaliActive() && searchItem) {
        const jDomain = constructJalaliDateDomain(referenceMoment, searchItem, selectedOptionIds);
        if (jDomain) {
            return jDomain;
        }
    }
    return originalConstructDateDomain(referenceMoment, searchItem, selectedOptionIds);
};

patch(SearchModel.prototype, {
    _enrichItem(searchItem) {
        if (searchItem.type === "dateFilter" || searchItem.type === "parentFilter") {
            setPersianQuarterLabels();
        }
        const enriched = super._enrichItem ? super._enrichItem(searchItem) : undefined;
        if (isJalaliActive() && enriched && (searchItem.type === "dateFilter" || searchItem.type === "parentFilter") && Array.isArray(enriched.options)) {
            const reference = toJalali(this.referenceMoment) || toJalali(luxon.DateTime.now());
            if (reference) {
                for (const opt of enriched.options) {
                    const monthOffset = parseGeneratorOffset(opt.id, "month");
                    if (monthOffset !== null) {
                        const target = shiftJalaliMonth(reference.year, reference.month, monthOffset);
                        opt.description = JALALI_MONTHS[target.month - 1];
                    } else if (QUARTER_IDS[opt.id]) {
                        opt.description = JALALI_SEASONS[QUARTER_IDS[opt.id] - 1];
                    } else {
                        const yearOffset = parseGeneratorOffset(opt.id, "year");
                        if (yearOffset !== null) {
                            opt.description = formatCompanyDigits(reference.year + yearOffset);
                        }
                    }
                }
            }
        }
        return enriched;
    },

    toggleParentFilter(searchItemId, generatorId) {
        setPersianQuarterLabels();
        if (!isJalaliActive() || typeof generatorId !== "string") {
            return super.toggleParentFilter(searchItemId, generatorId);
        }

        const selectedBefore = typeof this._getSelectedGeneratorIds === "function"
            ? this._getSelectedGeneratorIds(searchItemId)
            : [];
        const hadYear = selectedBefore.some((id) => String(id).startsWith("year"));
        const wasActive = selectedBefore.includes(generatorId);
        const result = super.toggleParentFilter(searchItemId, generatorId);

        const monthOffset = parseGeneratorOffset(generatorId, "month");
        if (!hadYear && !wasActive && monthOffset !== null) {
            const reference = toJalali(this.referenceMoment) || toJalali(luxon.DateTime.now());
            const target = reference && shiftJalaliMonth(reference.year, reference.month, monthOffset);
            if (target) {
                const desiredYearOffset = target.year - reference.year;
                const desiredYearId =
                    desiredYearOffset === 0
                        ? "year"
                        : `year${desiredYearOffset > 0 ? "+" : "-"}${Math.abs(desiredYearOffset)}`;
                for (const queryElement of this.query || []) {
                    if (
                        queryElement.searchItemId === searchItemId &&
                        String(queryElement.generatorId || "").startsWith("year")
                    ) {
                        queryElement.generatorId = desiredYearId;
                    }
                }
                if (typeof this._notify === "function") {
                    this._notify();
                }
            }
        }
        return result;
    },

    _getParentFilterDomain(searchItem, generatorIds, key = "domain") {
        if (!isJalaliActive() || (searchItem.type !== "dateFilter" && searchItem.type !== "parentFilter")) {
            return super._getParentFilterDomain(searchItem, generatorIds, key);
        }
        const result = constructJalaliDateDomain(
            this.referenceMoment,
            searchItem,
            generatorIds
        );
        return result ? result[key] : super._getParentFilterDomain(searchItem, generatorIds, key);
    },

    _getRelativeFilterDomain(searchItem, optionId, offset) {
        if (!isJalaliActive()) {
            return super._getRelativeFilterDomain(searchItem, optionId, offset);
        }
        const option = this._getRelativeFilterOption ? this._getRelativeFilterOption(searchItem, optionId) : null;
        if (!option) {
            return super._getRelativeFilterDomain(searchItem, optionId, offset);
        }

        const { granularity } = option;
        const reference = toJalali(this.referenceMoment) || toJalali(luxon.DateTime.now());
        if (!reference) {
            return super._getRelativeFilterDomain(searchItem, optionId, offset);
        }

        let start;
        let endExclusive;
        if (granularity === "year") {
            const yr = reference.year + offset;
            start = jalaliToLuxon(yr, 1, 1);
            endExclusive = jalaliToLuxon(yr + 1, 1, 1);
        } else if (granularity === "quarter") {
            const currentQ = Math.floor((reference.month - 1) / 3) + 1;
            const totalQ = reference.year * 4 + (currentQ - 1) + offset;
            const targetYear = Math.floor(totalQ / 4);
            const targetQ = ((totalQ % 4) + 4) % 4 + 1;
            const startMonth = (targetQ - 1) * 3 + 1;
            let nextYear = targetYear;
            let nextMonth = startMonth + 3;
            if (nextMonth > 12) {
                nextYear += 1;
                nextMonth -= 12;
            }
            start = jalaliToLuxon(targetYear, startMonth, 1);
            endExclusive = jalaliToLuxon(nextYear, nextMonth, 1);
        } else if (granularity === "month") {
            const shifted = shiftJalaliMonth(reference.year, reference.month, offset);
            let nextYear = shifted.year;
            let nextMonth = shifted.month + 1;
            if (nextMonth > 12) {
                nextYear += 1;
                nextMonth = 1;
            }
            start = jalaliToLuxon(shifted.year, shifted.month, 1);
            endExclusive = jalaliToLuxon(nextYear, nextMonth, 1);
        } else {
            return super._getRelativeFilterDomain(searchItem, optionId, offset);
        }

        const rightDate = endExclusive.minus({ milliseconds: 1 });
        return buildSpanDomain(
            searchItem.fieldName,
            searchItem.fieldType,
            searchItem.endFieldName,
            searchItem.endFieldType,
            start,
            rightDate
        );
    },
});
