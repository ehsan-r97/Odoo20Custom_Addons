/** @odoo-module **/

import { isJalaliActive, getJalaliConfig } from "./jalali_utils";

// Patch Intl.DateTimeFormat to force Persian calendar for Persian locales.
// Some Odoo screens format dates using Intl directly (bypassing Luxon).

function isPersianLocaleTag(tag) {
    return typeof tag === "string" && /^fa(\b|[-_])/i.test(tag);
}

function ensurePersianCalendarTag(tag) {
    if (!isPersianLocaleTag(tag) || !isJalaliActive()) {
        return tag;
    }
    // Canonicalize BCP-47 tag: replace '_' with '-' (e.g. fa_IR -> fa-IR)
    let s = String(tag).replace(/_/g, "-");
    const conf = getJalaliConfig();
    const nu = conf.digits === "english" ? "-nu-latn" : "";

    if (/-u-ca-[a-z0-9-]+/i.test(s)) {
        return s;
    }
    if (/-u-/i.test(s)) {
        // Insert calendar in existing unicode extension.
        return s.replace(/-u-/i, `-u-ca-persian${nu}-`);
    }
    return `${s}-u-ca-persian${nu}`;
}

function patchLocales(locales) {
    if (!locales) {
        // Use Luxon's default locale if available.
        try {
            const fallback = String(luxon?.Settings?.defaultLocale || "");
            if (fallback) {
                return ensurePersianCalendarTag(fallback);
            }
        } catch {
            // ignore
        }

        // Fall back to browser/document locale (some code uses Intl without passing locales).
        try {
            const candidates = [];
            if (typeof document !== "undefined") {
                const docLang = document.documentElement?.getAttribute?.("lang");
                if (docLang) candidates.push(String(docLang));
            }
            if (typeof navigator !== "undefined") {
                if (navigator.language) candidates.push(String(navigator.language));
                if (Array.isArray(navigator.languages)) {
                    candidates.push(...navigator.languages.map(String));
                }
            }
            const first = candidates.find(isPersianLocaleTag);
            if (first) {
                return ensurePersianCalendarTag(first);
            }
        } catch {
            // ignore
        }
        return locales;
    }

    if (Array.isArray(locales)) {
        return locales.map((l) => ensurePersianCalendarTag(String(l)));
    }

    return ensurePersianCalendarTag(String(locales));
}

const OriginalDateTimeFormat = Intl.DateTimeFormat;

function PatchedDateTimeFormat(locales, options) {
    // Don't interfere with explicit calendar choice.
    // Note: some Odoo screens request `numberingSystem: "latn"` while still
    // expecting the user's calendar; skipping on `latn` causes Gregorian leaks.
    if (options && options.calendar) {
        return new OriginalDateTimeFormat(locales, options);
    }
    const patched = patchLocales(locales);
    return new OriginalDateTimeFormat(patched, options);
}

PatchedDateTimeFormat.prototype = OriginalDateTimeFormat.prototype;
PatchedDateTimeFormat.supportedLocalesOf = OriginalDateTimeFormat.supportedLocalesOf.bind(OriginalDateTimeFormat);

Intl.DateTimeFormat = PatchedDateTimeFormat;
