/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { View } from "@web/views/view";
import { _t } from "@web/core/l10n/translation";

/** Fallback if RPC `get_emission_hub_nav` fails (offline / upgrade mismatch). */
function getHubSectionsFallback() {
    return [
        {
            name: _t("Category 1"),
            items: [
                {
                    name: _t("1.1 Stationary combustion"),
                    action: "ghg_base.action_ghg_emission_entry_category_1_1",
                },
                {
                    name: _t("1.2 Mobile combustion"),
                    action: "ghg_base.action_ghg_emission_entry_category_1_2",
                },
                {
                    name: _t("1.3 Process emissions"),
                    action: "ghg_base.action_ghg_emission_entry_category_1_3",
                },
                {
                    name: _t("1.4 Fugitive emissions"),
                    action: "ghg_base.action_ghg_emission_entry_category_1_4",
                },
                {
                    name: _t("1.5 LULUCF"),
                    action: "ghg_base.action_ghg_emission_entry_category_1_5",
                },
                {
                    name: _t("Biomass CO2 (Category 1)"),
                    action: "ghg_base.action_ghg_emission_entry_category_1_bio",
                },
            ],
        },
        {
            name: _t("Category 2"),
            items: [
                {
                    name: _t("2.1 Imported electricity"),
                    action: "ghg_base.action_ghg_emission_entry_cat2_imported_electricity",
                },
                {
                    name: _t("2.2 Imported energy (steam, heat…)"),
                    action: "ghg_base.action_ghg_emission_entry_category_2_2",
                },
            ],
        },
        {
            name: _t("Category 3"),
            items: [
                {
                    name: _t("3.1 Upstream transport"),
                    action: "ghg_base.action_ghg_emission_entry_category_3_1",
                },
                {
                    name: _t("3.2 Downstream transport"),
                    action: "ghg_base.action_ghg_emission_entry_category_3_2",
                },
                {
                    name: _t("3.3 Employee commuting"),
                    action: "ghg_base.action_ghg_emission_entry_category_3_3",
                },
                {
                    name: _t("3.4 Client and visitor transport"),
                    action: "ghg_base.action_ghg_emission_entry_category_3_4",
                },
                {
                    name: _t("3.5 Business travel"),
                    action: "ghg_base.action_ghg_emission_entry_category_3_5",
                },
            ],
        },
        {
            name: _t("Category 4"),
            items: [
                {
                    name: _t("4.1 Purchased goods"),
                    action: "ghg_base.action_ghg_emission_entry_category_4_1",
                },
                {
                    name: _t("4.2 Capital goods"),
                    action: "ghg_base.action_ghg_emission_entry_category_4_2",
                },
                {
                    name: _t("4.3 Waste disposal"),
                    action: "ghg_base.action_ghg_emission_entry_category_4_3",
                },
                {
                    name: _t("4.4 Use of assets"),
                    action: "ghg_base.action_ghg_emission_entry_category_4_4",
                },
                {
                    name: _t("4.5 Other services"),
                    action: "ghg_base.action_ghg_emission_entry_category_4_5",
                },
            ],
        },
        {
            name: _t("Category 5"),
            items: [
                {
                    name: _t("5.1 Product use stage"),
                    action: "ghg_base.action_ghg_emission_entry_category_5_1",
                },
                {
                    name: _t("5.2 Downstream leased assets"),
                    action: "ghg_base.action_ghg_emission_entry_category_5_2",
                },
                {
                    name: _t("5.3 End of life"),
                    action: "ghg_base.action_ghg_emission_entry_category_5_3",
                },
                {
                    name: _t("5.4 Investments"),
                    action: "ghg_base.action_ghg_emission_entry_category_5_4",
                },
            ],
        },
        {
            name: _t("Category 6"),
            items: [
                {
                    name: _t("6 Other indirect"),
                    action: "ghg_base.action_ghg_emission_entry_category_6_other",
                },
            ],
        },
    ];
}

export class GhgEmissionEntryHub extends Component {
    static template = "ghg_base.GhgEmissionEntryHub";
    static components = { View };

    emptyNavMessage = _t(
        "No activity categories are listed for this company. " +
            "Ask an administrator to open Settings → Companies → your company → tab “GHG” " +
            "and either clear the filter (show all) or add the categories you need. " +
            "You can still use the menu “Emission entries” to work with every category."
    );

    setup() {
        this.action = useService("action");
        this.orm = useService("orm");
        this.sections = [];
        this.title = _t("Emission entries by category");
        this.state = useState({
            selectedAction: null,
            viewProps: null,
            viewError: null,
            loadingView: true,
        });
        onWillStart(async () => {
            let sections = getHubSectionsFallback();
            try {
                const payload = await this.orm.call(
                    "ghg.emission.entry",
                    "get_emission_hub_nav",
                    []
                );
                if (Array.isArray(payload?.sections)) {
                    sections = payload.sections;
                }
            } catch (e) {
                console.warn("GHG hub: server nav failed, using defaults", e);
            }
            this.sections = sections;
            const first = this.sections[0]?.items?.[0];
            if (first) {
                await this.selectCategory(first);
            } else {
                this.state.loadingView = false;
            }
        });
    }

    actionToViewProps(action) {
        const views = action.views ? [...action.views] : [[false, "list"], [false, "form"]];
        const primary = views.find((v) => v[1] !== "search") || views[0];
        const props = {
            resModel: action.res_model,
            type: primary[1] || "list",
            views,
            context: action.context || {},
            domain: action.domain || [],
            loadActionMenus: false,
            loadIrFilters: false,
            // Embedded <View> is not under ActionManager: list's default selectRecord/createRecord are no-ops.
            // Open form (or new) via the main action stack so the correct form views / inheritance apply.
            selectRecord: (resId, opts = {}) => this.openHubEntryForm(action, resId, opts),
            createRecord: () => this.openHubEntryForm(action, false, {}),
        };
        const searchRow = views.find((v) => v[1] === "search");
        if (searchRow && searchRow[0]) {
            props.searchViewId = searchRow[0];
        }
        return props;
    }

    /**
     * @param {object} action act_window dict from loadAction
     * @param {number|false} resId
     * @param {{ activeIds?: number[], readonly?: boolean, newWindow?: boolean }} opts
     */
    openHubEntryForm(action, resId, { activeIds, readonly, newWindow } = {}) {
        const payload = { ...action };
        return this.action.doAction(payload, {
            viewType: "form",
            props: {
                resId: resId || false,
                resIds: activeIds,
                readonly,
            },
            newWindow,
        });
    }

    async selectCategory(item) {
        if (!item?.action) {
            return;
        }
        this.state.selectedAction = item.action;
        this.state.viewError = null;
        this.state.loadingView = true;
        this.state.viewProps = null;
        try {
            const loaded = await this.action.loadAction(item.action);
            this.state.viewProps = this.actionToViewProps(loaded);
        } catch (e) {
            this.state.viewError = e?.message || String(e);
            this.state.viewProps = null;
        } finally {
            this.state.loadingView = false;
        }
    }
}

registry.category("actions").add("ghg_base.GhgEmissionEntryHub", GhgEmissionEntryHub);
