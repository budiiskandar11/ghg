/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const TYPE_COLOR_CLASS = {
    electricity: "ghg-et-seg--electricity",
    fuel: "ghg-et-seg--fuel",
    rail_travel: "ghg-et-seg--rail",
    other: "ghg-et-seg--other",
    unknown: "ghg-et-seg--unknown",
};

export class GhgEmissionTypeDashboard extends Component {
    static template = "ghg_base.GhgEmissionTypeDashboard";

    setup() {
        this.orm = useService("orm");
        const ac = this.props.action?.context || {};
        this.state = useState({
            loading: true,
            error: null,
            data: null,
            dateFrom: ac.ghg_date_from || "",
            dateTo: ac.ghg_date_to || "",
        });
        onWillStart(() => this.loadData());
    }

    async loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const payload = await this.orm.call(
                "ghg.emission.dashboard",
                "get_emission_type_dashboard_data",
                [this.state.dateFrom || false, this.state.dateTo || false]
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

    formatTonne(value) {
        if (value == null || Number.isNaN(Number(value))) {
            return "—";
        }
        return new Intl.NumberFormat(undefined, {
            maximumFractionDigits: 3,
            minimumFractionDigits: 0,
        }).format(Number(value));
    }

    monthSeriesLabel(row) {
        if (!row || row.year == null || row.month == null) {
            return "";
        }
        const d = new Date(Number(row.year), Number(row.month) - 1, 1);
        return d.toLocaleDateString(undefined, { month: "short", year: "numeric" });
    }

    typeColorClass(key) {
        return TYPE_COLOR_CLASS[key] || "ghg-et-seg--other";
    }

    /** Segment height as % of the month stack (sums to 100 for non-zero total). */
    stackSegPct(row, typeKey) {
        const t = Number(row?.total) || 0;
        if (t <= 0) {
            return 0;
        }
        const v = Number(row?.by_type?.[typeKey]) || 0;
        return Math.min(100, (v / t) * 100);
    }

    formatSegTitle(mo, typeKey) {
        const v = mo?.by_type?.[typeKey];
        return `${typeKey}: ${this.formatTonne(v)}`;
    }

    legendRows() {
        const d = this.state.data;
        if (!d?.type_order?.length) {
            return [];
        }
        const labels = Object.fromEntries(
            (d.totals_by_type || []).map((r) => [r.key, r.label])
        );
        return d.type_order.map((k) => ({ key: k, label: labels[k] || k }));
    }

    onDateFrom(ev) {
        this.state.dateFrom = ev.target.value;
    }

    onDateTo(ev) {
        this.state.dateTo = ev.target.value;
    }
}

registry.category("actions").add("ghg_base.GhgEmissionTypeDashboard", GhgEmissionTypeDashboard);
