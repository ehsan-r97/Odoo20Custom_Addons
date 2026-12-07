/** @odoo-module **/

import { registry } from "@web/core/registry";
import {
    gregorianToJalali,
    leftPad,
    toEnglishDigits,
    formatCompanyDigits,
    isJalaliActive,
} from "./jalali_utils";

const formattersRegistry = registry.category("formatters");

function isPersian() {
    return isJalaliActive();
}

function convertGregorianStringToJalali(str) {
    if (!str || typeof str !== "string") return str;
    const normalized = toEnglishDigits(str.trim());

    // 1. Year first: YYYY/MM/DD or YYYY-MM-DD
    const yFirstMatch = normalized.match(/(\d{4})([/-])(\d{1,2})\2(\d{1,2})/);
    if (yFirstMatch) {
        const gy = parseInt(yFirstMatch[1], 10);
        const gm = parseInt(yFirstMatch[3], 10);
        const gd = parseInt(yFirstMatch[4], 10);
        if (gy >= 1700 && gm >= 1 && gm <= 12 && gd >= 1 && gd <= 31) {
            const j = gregorianToJalali(gy, gm, gd);
            const jDateStr = `${j.jy}${yFirstMatch[2]}${leftPad(j.jm, 2)}${yFirstMatch[2]}${leftPad(j.jd, 2)}`;
            const replaced = normalized.replace(yFirstMatch[0], jDateStr);
            return formatCompanyDigits(replaced);
        }
    }

    // 2. Day or Month first: DD/MM/YYYY, MM/DD/YYYY, DD-MM-YYYY
    const dFirstMatch = normalized.match(/(\d{1,2})([/-])(\d{1,2})\2(\d{4})/);
    if (dFirstMatch) {
        const n1 = parseInt(dFirstMatch[1], 10);
        const n2 = parseInt(dFirstMatch[3], 10);
        const gy = parseInt(dFirstMatch[4], 10);
        if (gy >= 1700) {
            let gd, gm;
            if (n2 > 12 && n1 <= 12) {
                gm = n1;
                gd = n2;
            } else {
                gd = n1;
                gm = n2;
            }
            if (gm >= 1 && gm <= 12 && gd >= 1 && gd <= 31) {
                const j = gregorianToJalali(gy, gm, gd);
                const jDateStr = `${j.jy}/${leftPad(j.jm, 2)}/${leftPad(j.jd, 2)}`;
                const replaced = normalized.replace(dFirstMatch[0], jDateStr);
                return formatCompanyDigits(replaced);
            }
        }
    }

    return str;
}

function patchFormatter(name) {
    const original = formattersRegistry.get(name);
    if (!original) return;

    if (formattersRegistry.contains(name)) {
        formattersRegistry.remove(name);
    }

    formattersRegistry.add(name, (value, options = {}) => {
        const formatted = original(value, options);
        if (!isPersian() || typeof formatted !== "string" || !formatted) {
            return formatted;
        }
        return convertGregorianStringToJalali(formatted);
    });
}

patchFormatter("date");
patchFormatter("datetime");
