/** @odoo-module **/

import { Message } from "@mail/core/common/message";
import { patch } from "@web/core/utils/patch";
import { localization } from "@web/core/l10n/localization";
import { _t } from "@web/core/l10n/translation";
import { user } from "@web/core/user";
import { deserializeDate, deserializeDateTime } from "@web/core/l10n/dates";
import { gregorianToJalali, leftPad, toPersianDigits, formatCompanyDigits, isJalaliActive } from "./jalali_utils";

const { DateTime } = luxon;

function isPersianLocale() {
    return isJalaliActive();
}

function formatDigits(env, val) {
    if (val === null || val === undefined) return "";
    const service = env?.services?.persian_calendar;
    if (service && typeof service.toDigits === "function") {
        return service.toDigits(val);
    }
    return formatCompanyDigits(val);
}

function toJalaliDateString(datetime, env) {
    if (!datetime) {
        return "";
    }
    const j = gregorianToJalali(datetime.year, datetime.month, datetime.day);
    const dateStr = `${j.jy}/${leftPad(j.jm, 2)}/${leftPad(j.jd, 2)}`;
    return formatDigits(env, dateStr);
}

function toJalaliDateValueString(value, env) {
    if (!value) {
        return "";
    }
    const datetime = value.year
        ? value
        : DateTime.fromJSDate(value instanceof Date ? value : new Date(value));
    return toJalaliDateString(datetime, env);
}

function toTimeString(datetime, showSeconds = false, env) {
    if (!datetime) {
        return "";
    }
    let timeStr;
    if (showSeconds) {
        timeStr = `${leftPad(datetime.hour, 2)}:${leftPad(datetime.minute, 2)}:${leftPad(datetime.second, 2)}`;
    } else {
        timeStr = datetime.toLocaleString(DateTime.TIME_SIMPLE, { locale: user.lang }).replace(" ", " ");
    }
    return formatDigits(env, timeStr);
}

patch(Message.prototype, {
    get dateDay() {
        if (!isPersianLocale()) {
            return super.dateDay;
        }
        if (this.datetime.hasSame(DateTime.now(), "day")) {
            return _t("امروز");
        }
        return toJalaliDateString(this.datetime, this.env);
    },

    get dateSimpleWithDay() {
        if (!isPersianLocale()) {
            return super.dateSimpleWithDay;
        }
        const time = toTimeString(this.datetime, false, this.env);
        if (this.datetime.hasSame(DateTime.now(), "day")) {
            return time;
        }
        if (this.datetime.hasSame(DateTime.now().minus({ day: 1 }), "day")) {
            return _t("دیروز در %(time)s", { time });
        }
        return `${toJalaliDateString(this.datetime, this.env)} ${time}`;
    },

    get datetimeShort() {
        if (!isPersianLocale()) {
            return super.datetimeShort;
        }
        return `${toJalaliDateString(this.datetime, this.env)} ${toTimeString(this.datetime, true, this.env)}`;
    },

    formatTracking(trackingFieldInfo, trackingValue) {
        if (!isPersianLocale()) {
            return super.formatTracking(...arguments);
        }
        switch (trackingFieldInfo.fieldType) {
            case "date": {
                const value = trackingValue ? deserializeDate(trackingValue) : trackingValue;
                return toJalaliDateValueString(value, this.env);
            }
            case "datetime": {
                const value = trackingValue ? deserializeDateTime(trackingValue) : trackingValue;
                if (!value) {
                    return "";
                }
                return `${toJalaliDateValueString(value, this.env)} ${toTimeString(value, true, this.env)}`;
            }
            default:
                return super.formatTracking(...arguments);
        }
    },
});
