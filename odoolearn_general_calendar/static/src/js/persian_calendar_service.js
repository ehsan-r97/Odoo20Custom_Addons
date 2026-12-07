/** @odoo-module **/

import { registry } from "@web/core/registry";
import { localization } from "@web/core/l10n/localization";
import { user } from "@web/core/user";
import {
    JalaliDate,
    gregorianToJalali,
    jalaliToGregorian,
    toPersianDigits,
    toEnglishDigits,
    JALALI_MONTHS,
    JALALI_WEEKDAYS,
} from "./jalali_utils";

export const persianCalendarService = {
    dependencies: ["orm"],
    async start(env, { orm }) {
        const sessionConf = window.odoo?.__session_info__?.jalali_calendar;
        let config = {
            digits: "persian",
            show_gregorian: true,
            enabled: true,
            ...(sessionConf || {}),
        };

        // Attempt to load company-level settings
        try {
            const serverConfig = await orm.call("res.company", "get_jalali_calendar_config", []);
            if (serverConfig) {
                config = { ...config, ...serverConfig };
                if (window.odoo?.__session_info__) {
                    window.odoo.__session_info__.jalali_calendar = { ...config };
                }
            }
        } catch {
            // Use defaults gracefully if orm is not ready
        }

        function isPersianLocale() {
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
            return false;
        }

        function isJalaliActive() {
            if (config.enabled === false) {
                return false;
            }
            return isPersianLocale();
        }

        return {
            isPersianLocale,
            isJalaliActive,
            get config() {
                return config;
            },
            updateConfig(newConfig) {
                config = { ...config, ...newConfig };
            },
            toDigits(str) {
                if (config.digits === "persian") {
                    return toPersianDigits(str);
                }
                return toEnglishDigits(str);
            },
            format(date, pattern = "YYYY/MM/DD") {
                const jDate = new JalaliDate(date);
                return jDate.format(pattern, config.digits === "persian");
            },
            JalaliDate,
            gregorianToJalali,
            jalaliToGregorian,
            JALALI_MONTHS,
            JALALI_WEEKDAYS,
        };
    },
};

registry.category("services").add("persian_calendar", persianCalendarService);
