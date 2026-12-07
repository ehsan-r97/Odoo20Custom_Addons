/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { DateTimeField } from "@web/views/fields/datetime/datetime_field";
import { localization } from "@web/core/l10n/localization";

function isPersian() {
    const code = String(localization?.code || "").toLowerCase();
    return code === "fa" || code.startsWith("fa-") || code.startsWith("fa_");
}

patch(DateTimeField.prototype, {
    getPickerProps() {
        const pickerProps = super.getPickerProps();
        if (isPersian()) {
            // User requirement: Remove collective range mode from the calendar popup.
            // The calendar popup is always a clean, standard, single-date picker.
            // To select from date to date, user simply clicks start date and end date separately.
            pickerProps.range = false;
            pickerProps.showRangeToggler = false;
        }
        return pickerProps;
    },

    getFormattedValue(valueIndex, numeric = this.props.numeric) {
        // Enforce consistent numeric formatting in Persian so start and end dates
        // are symmetrical (e.g. 1405/08/23 -> 1405/08/27) rather than mixing numbers with text.
        const effectiveNumeric = isPersian() ? true : numeric;
        let formatted = super.getFormattedValue(valueIndex, effectiveNumeric);
        if (isPersian() && formatted) {
            const service = this.env?.services?.persian_calendar;
            if (service && typeof service.toDigits === "function") {
                formatted = service.toDigits(formatted);
            }
        }
        return formatted;
    },

    get isPersianLocale() {
        return isPersian();
    },

    get durationBadgeText() {
        const vals = this.values;
        if (!vals || !vals[0] || !vals[1]) {
            return null;
        }
        const [start, end] = vals;
        if (!start || !end || !start.isValid || !end.isValid || end < start) {
            return null;
        }
        const isFa = isPersian();
        const service = this.env?.services?.persian_calendar;
        const toDigits = (val) => (isFa && service && typeof service.toDigits === "function" ? service.toDigits(val) : val);

        if (this.field?.type === "date") {
            const days = Math.round(end.startOf("day").diff(start.startOf("day"), "days").days) + 1;
            return isFa ? `مدت: ${toDigits(days)} روز` : `${days} d`;
        } else {
            const diffHours = Math.round(end.diff(start, "hours").hours * 10) / 10;
            if (diffHours >= 24) {
                const days = Math.floor(diffHours / 24);
                const remHours = Math.round(diffHours % 24);
                if (remHours === 0) {
                    return isFa ? `مدت: ${toDigits(days)} روز` : `${days} d`;
                }
                return isFa
                    ? `مدت: ${toDigits(days)} روز و ${toDigits(remHours)} ساعت`
                    : `${days}d ${remHours}h`;
            } else if (diffHours >= 1) {
                const wholeHours = Math.floor(diffHours);
                const remMins = Math.round((diffHours - wholeHours) * 60);
                if (remMins > 0) {
                    return isFa
                        ? `مدت: ${toDigits(wholeHours)} ساعت و ${toDigits(remMins)} دقیقه`
                        : `${wholeHours}h ${remMins}m`;
                }
                return isFa ? `مدت: ${toDigits(wholeHours)} ساعت` : `${wholeHours} h`;
            } else {
                const diffMins = Math.max(1, Math.round(end.diff(start, "minutes").minutes));
                return isFa ? `مدت: ${toDigits(diffMins)} دقیقه` : `${diffMins} min`;
            }
        }
    },

    get durationTooltip() {
        const vals = this.values;
        if (!vals || !vals[0] || !vals[1]) {
            return "";
        }
        const [start, end] = vals;
        if (!start || !end || !start.isValid || !end.isValid) {
            return "";
        }
        const isFa = isPersian();
        return isFa ? "طول مدت بازه زمانی انتخاب‌شده" : "Selected range duration";
    },
});
