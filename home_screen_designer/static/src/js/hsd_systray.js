/**
 * Top bar button opening the designer panel.
 */
import { Component, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { hsdStore } from "./hsd_store";

export class HsdSystray extends Component {
    static template = "home_screen_designer.Systray";
    props = useProps({});

    setup() {
        this.hsd = useService("home_screen_designer");
    }

    get active() {
        return hsdStore.panelOpen;
    }

    onClick() {
        if (hsdStore.panelOpen) {
            this.hsd.closePanel();
        } else {
            this.hsd.openPanel();
        }
    }
}

registry.category("systray").add("home_screen_designer", {
    Component: HsdSystray,
    isDisplayed: () => Boolean(hsdStore.state?.can_customize),
}, { sequence: 40 });
