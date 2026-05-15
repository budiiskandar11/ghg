/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

const DASHBOARD_DRILL_ENABLED = false;

export class GhgDashboard extends Component {
    static template = "ghg_base.GhgDashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        const ac = this.props.action?.context || {};
        this.state = useState({
            loading: true,
            error: null,
            data: null,
            dateFrom: ac.ghg_date_from || "",
            dateTo: ac.ghg_date_to || "",
            totalSeriesMode: "month",
        });
        onWillStart(() => this.loadData());
    }

    async loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const args = [
                this.state.dateFrom || false,
                this.state.dateTo || false,
            ];
            const payload = await this.orm.call(
                "ghg.emission.dashboard",
                "get_dashboard_data",
                args,
                { context: this._rpcDrillContext() }
            );
            this.state.data = payload;
            if (payload.period?.from) {
                this.state.dateFrom = payload.period.from;
            }
            if (payload.period?.to) {
                this.state.dateTo = payload.period.to;
            }
        } catch (e) {
            this.state.error = e?.message || String(e);
            this.state.data = null;
        } finally {
            this.state.loading = false;
        }
    }

    get hasDrillContext() {
        return Object.keys(this._rpcDrillContext()).length > 0;
    }

    formatTonne(value) {
        if (value == null || Number.isNaN(Number(value))) {
            return "—";
        }
        return new Intl.NumberFormat(undefined, {
            maximumFractionDigits: 3,
            minimumFractionDigits: 0,
        }).format(Number(value));
    }

    formatCategory1Tonne(value) {
        if (value == null || Number.isNaN(Number(value))) {
            return "—";
        }
        const n = Number(value);
        return new Intl.NumberFormat(undefined, {
            minimumFractionDigits: 1,
            maximumFractionDigits: 6,
        }).format(n);
    }

    formatPct(value) {
        if (value === false || value == null || Number.isNaN(Number(value))) {
            return "—";
        }
        const v = Number(value);
        const sign = v > 0 ? "+" : "";
        return `${sign}${new Intl.NumberFormat(undefined, {
            maximumFractionDigits: 2,
            minimumFractionDigits: 0,
        }).format(v)}%`;
    }

    /** Max t CO2e in a monthly series (chart scale). */
    monthSeriesMax(series) {
        if (!series?.length) {
            return 1;
        }
        const m = Math.max(...series.map((r) => Number(r.tonne) || 0), 0);
        return m > 0 ? m : 1;
    }

    /** Bar height % for a vertical month chart. */
    monthSeriesBarPct(tonne, series) {
        const m = this.monthSeriesMax(series);
        const v = Number(tonne) || 0;
        if (m <= 0) {
            return 0;
        }
        return Math.min(100, (v / m) * 100);
    }

    /** Short month label (locale-aware). */
    monthSeriesLabel(row) {
        if (!row || row.year == null || row.month == null) {
            return "";
        }
        const d = new Date(Number(row.year), Number(row.month) - 1, 1);
        return d.toLocaleDateString(undefined, { month: "short", year: "numeric" });
    }

    scopeDonutStyle(rows) {
        const parts = [];
        let at = 0;
        const colors = { "1": "#2f7d5e", "2": "#4a6fa5", "3": "#c97a2d" };
        for (const r of rows || []) {
            const pct = Math.max(0, Number(r?.pct) || 0);
            if (!pct) {
                continue;
            }
            const end = Math.min(100, at + pct);
            parts.push(`${colors[r.scope] || "#9aa9a2"} ${at}% ${end}%`);
            at = end;
            if (at >= 100) {
                break;
            }
        }
        if (!parts.length) {
            return "background: conic-gradient(#dfe8e4 0 100%);";
        }
        return `background: conic-gradient(${parts.join(", ")});`;
    }

    setTotalSeriesMode(mode) {
        this.state.totalSeriesMode = mode === "year" ? "year" : "month";
    }

    totalSeries() {
        if (this.state.totalSeriesMode === "year") {
            return this.state.data?.total_by_year || [];
        }
        return this.state.data?.total_by_month || [];
    }

    totalSeriesLabel(row) {
        if (this.state.totalSeriesMode === "year") {
            return String(row?.year || "");
        }
        return this.monthSeriesLabel(row);
    }

    /** Keys passed to RPC so server applies the same drill filters as the client action context. */
    _rpcDrillContext() {
        const ctx = this.props.action?.context || {};
        const out = {};
        for (const [k, v] of Object.entries(ctx)) {
            if (k.startsWith("ghg_drill_")) {
                out[k] = v;
            }
        }
        return out;
    }

    /**
     * Open this dashboard again (same client action) with optional period and drill filters.
     * Drill keys use prefix ghg_drill_* and are read by ghg.emission.dashboard.get_dashboard_data.
     */
    openDrillDashboard(title, { dateFrom, dateTo, drill = {} } = {}) {
        if (!DASHBOARD_DRILL_ENABLED) {
            return;
        }
        const df = dateFrom ?? this.state.dateFrom;
        const dt = dateTo ?? this.state.dateTo;
        const context = {
            ghg_date_from: df,
            ghg_date_to: dt,
        };
        for (const [k, v] of Object.entries(drill)) {
            if (v !== undefined && v !== null && v !== "") {
                context[k] = v;
            }
        }
        this.action.doAction({
            type: "ir.actions.client",
            name: title || _t("GHG Dashboard"),
            tag: "ghg_base.GhgDashboard",
            target: "current",
            context,
        });
    }

    drillCard(kind) {
        const p = this.state.data?.period;
        if (kind === "co2e") {
            if (Object.keys(this._rpcDrillContext()).length) {
                this.openDrillDashboard(_t("GHG Dashboard"), {
                    dateFrom: p?.from,
                    dateTo: p?.to,
                    drill: {},
                });
            }
            return;
        }
        if (kind === "other") {
            this.openDrillDashboard(_t("GHG — other gases"), {
                drill: { ghg_drill_gas: "other" },
            });
            return;
        }
        const sym = String(kind || "").toUpperCase();
        this.openDrillDashboard(_t("GHG — %s", sym), {
            drill: { ghg_drill_gas: sym },
        });
    }

    drillFacilityColumn(sectionId, col) {
        if (!sectionId || !col || col.key === "fac_others") {
            return;
        }
        const drill = { ghg_drill_section_id: sectionId };
        if (col.key === "fac_none") {
            drill.ghg_drill_no_facility = true;
        } else {
            drill.ghg_drill_facility_id = col.id;
        }
        this.openDrillDashboard(col.name || _t("GHG Dashboard"), { drill });
    }

    /**
     * Open the standard emission entry list (same model/views as menu "by category")
     * filtered by category and optional extra domain (e.g. facility column).
     */
    async _openEmissionEntriesForCategory(catrow, extraDomain = [], { actionName } = {}) {
        const cid = catrow?.category_id;
        if (!cid) {
            return;
        }
        const base = await this.action.loadAction("ghg_base.action_ghg_emission_entry");
        const domain = [["category_id", "=", cid], ...extraDomain];
        const df = this.state.dateFrom;
        const dt = this.state.dateTo;
        if (df) {
            domain.push(["activity_date", ">=", df]);
        }
        if (dt) {
            domain.push(["activity_date", "<=", dt]);
        }
        const title = actionName || catrow.name || base.name;
        const context = { ...(base.context || {}), default_category_id: cid };
        await this.action.doAction({
            ...base,
            name: title,
            domain,
            context,
        });
    }

    async drillCategoryRow(sectionId, catrow) {
        await this._openEmissionEntriesForCategory(catrow);
    }

    async drillCategoryFacility(sectionId, catrow, col) {
        if (!catrow?.category_id || !col || col.key === "fac_others") {
            return;
        }
        const extra = [];
        if (col.key === "fac_none") {
            extra.push(["facility_id", "=", false]);
        } else {
            extra.push(["facility_id", "=", col.id]);
        }
        const actionName =
            `${catrow.name || ""} — ${col.name || ""}`.trim() || undefined;
        await this._openEmissionEntriesForCategory(catrow, extra, { actionName });
    }

    drillMonth(sectionId, mo) {
        if (!sectionId || !mo?.year || !mo?.month) {
            return;
        }
        const y = Number(mo.year);
        const m = Number(mo.month);
        const pad = (n) => String(n).padStart(2, "0");
        const last = new Date(y, m, 0).getDate();
        const fromStr = `${y}-${pad(m)}-01`;
        const toStr = `${y}-${pad(m)}-${pad(last)}`;
        this.openDrillDashboard(this.monthSeriesLabel(mo), {
            dateFrom: fromStr,
            dateTo: toStr,
            drill: { ghg_drill_section_id: sectionId },
        });
    }

    drillTotalMonth(mo) {
        if (!mo?.year || !mo?.month) {
            return;
        }
        const y = Number(mo.year);
        const m = Number(mo.month);
        const pad = (n) => String(n).padStart(2, "0");
        const last = new Date(y, m, 0).getDate();
        const fromStr = `${y}-${pad(m)}-01`;
        const toStr = `${y}-${pad(m)}-${pad(last)}`;
        this.openDrillDashboard(this.monthSeriesLabel(mo), {
            dateFrom: fromStr,
            dateTo: toStr,
            drill: {},
        });
    }

    drillTotalYear(row) {
        if (!row?.year) {
            return;
        }
        const y = Number(row.year);
        this.openDrillDashboard(String(y), {
            dateFrom: `${y}-01-01`,
            dateTo: `${y}-12-31`,
            drill: {},
        });
    }

    drillFacilityRow(row) {
        if (!row || row.id === false || row.id === null) {
            this.openDrillDashboard(row?.name || _t("GHG — no facility"), {
                drill: { ghg_drill_no_facility: true },
            });
            return;
        }
        this.openDrillDashboard(row.name || _t("GHG Dashboard"), {
            drill: { ghg_drill_facility_id: row.id },
        });
    }

    onDateFrom(ev) {
        this.state.dateFrom = ev.target.value;
    }

    onDateTo(ev) {
        this.state.dateTo = ev.target.value;
    }
}

registry.category("actions").add("ghg_base.GhgDashboard", GhgDashboard);
