/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";

export class PersianCalendarAbout extends Component {
    static template = "odoolearn_general_calendar.AboutPage";

    openWebsite() {
        window.open("https://odoolearn.ir", "_blank");
    }

    sendEmail() {
        window.location.href = "mailto:info@odoolearn.ir?subject=مشاوره و پشتیبانی تقویم شمسی اودو";
    }
}

registry.category("actions").add("odoolearn_calendar_about_action", PersianCalendarAbout);
