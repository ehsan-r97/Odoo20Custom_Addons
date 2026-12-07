/** @odoo-module **/

import { browser } from "@web/core/browser/browser";

function fallbackCopyText(text) {
    if (!text) {
        return false;
    }
    let successful = false;
    const textArea = document.createElement("textarea");
    textArea.value = text;
    textArea.style.position = "fixed";
    textArea.style.left = "-999999px";
    textArea.style.top = "-999999px";
    textArea.setAttribute("readonly", "");
    document.body.appendChild(textArea);
    textArea.focus();
    textArea.select();
    try {
        successful = document.execCommand("copy");
    } catch (err) {
        if (browser.console && browser.console.warn) {
            browser.console.warn("Fallback copy failed:", err);
        }
    }
    document.body.removeChild(textArea);
    return successful;
}

// Polyfill browser.navigator.clipboard for insecure HTTP contexts (e.g. LAN IPs)
const safeClipboard = {
    async writeText(text) {
        if (window.isSecureContext && window.navigator?.clipboard?.writeText) {
            try {
                return await window.navigator.clipboard.writeText(text);
            } catch {
                // fall back to execCommand below
            }
        }
        if (fallbackCopyText(text)) {
            return Promise.resolve();
        }
        return Promise.reject(new Error("کپی متن در کلیپ‌بورد با خطا مواجه شد."));
    },
    async write(items) {
        if (window.isSecureContext && window.navigator?.clipboard?.write) {
            try {
                return await window.navigator.clipboard.write(items);
            } catch {
                // fall back
            }
        }
        if (items && items.length > 0) {
            for (const item of items) {
                if (item.types && item.types.includes("text/plain")) {
                    try {
                        const blob = await item.getType("text/plain");
                        const text = await blob.text();
                        if (fallbackCopyText(text)) {
                            return Promise.resolve();
                        }
                    } catch {
                        // pass
                    }
                }
            }
        }
        return Promise.resolve();
    },
};

try {
    if (!browser.navigator.clipboard || !browser.navigator.clipboard.writeText) {
        browser.navigator.clipboard = safeClipboard;
    }
} catch {
    try {
        Object.defineProperty(browser.navigator, "clipboard", {
            value: safeClipboard,
            configurable: true,
            writable: true,
        });
    } catch {
        // Ignore if non-configurable
    }
}
