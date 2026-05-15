/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { ListRenderer } from "@web/views/list/list_renderer";

const GHG_OU_CHART_HEX = /^#[0-9a-f]{6}$/i;

export class GhgCategoryEntryKpiContent extends Component {
    static template = "ghg_base.GhgCategoryEntryKpiContent";
    static props = {
        categoryId: Number,
    };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            loading: true,
            error: null,
            data: null,
            dateFrom: "",
            dateTo: "",
        });
        onWillStart(() => this.loadData());
    }

    async loadData(categoryIdOverride) {
        const cid = categoryIdOverride ?? this.props.categoryId;
        if (!cid) {
            this.state.loading = false;
            return;
        }
        this.state.loading = true;
        this.state.error = null;
        try {
            const payload = await this.orm.call(
                "ghg.emission.dashboard",
                "get_entry_category_dashboard_data",
                [cid, this.state.dateFrom || false, this.state.dateTo || false]
            );
            if (payload.error) {
                this.state.error = payload.error;
                this.state.data = null;
            } else {
                this.state.data = payload;
                if (payload.period?.from) {
                    this.state.dateFrom = payload.period.from;
                }
                if (payload.period?.to) {
                    this.state.dateTo = payload.period.to;
                }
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

    monthLabel(mo) {
        if (!mo || mo.year == null || mo.month == null) {
            return "";
        }
        const d = new Date(Number(mo.year), Number(mo.month) - 1, 1);
        return d.toLocaleDateString(undefined, { month: "short", year: "numeric" });
    }

    onDateFrom(ev) {
        this.state.dateFrom = ev.target.value;
    }

    onDateTo(ev) {
        this.state.dateTo = ev.target.value;
    }

    extraStackBarPct(mk) {
        const ex = this.state.data?.extra;
        if (!ex?.months?.length || !ex.series?.length) {
            return 0;
        }
        const monthTotals = ex.months.map((m) =>
            ex.series.reduce((s, ser) => s + Number(ser.by_month?.[m] || 0), 0)
        );
        const maxM = Math.max(...monthTotals, 1e-9);
        const thisTotal = ex.series.reduce((s, ser) => s + Number(ser.by_month?.[mk] || 0), 0);
        return Math.min(100, (thisTotal / maxM) * 100);
    }

    extraStackSegPct(mk, ser) {
        const ex = this.state.data?.extra;
        if (!ex?.series?.length) {
            return 0;
        }
        const v = Number(ser.by_month?.[mk] || 0);
        const tot = ex.series.reduce((s, r) => s + Number(r.by_month?.[mk] || 0), 0) || 1e-9;
        return Math.min(100, (v / tot) * 100);
    }

    extraSegTitle(mk, ser) {
        const v = ser?.by_month?.[mk];
        return `${ser.label}: ${this.formatTonne(v)}`;
    }

    hasExtraSeries() {
        const ex = this.state.data?.extra;
        return Boolean(ex && ex.series && ex.series.length);
    }

    showMonthOuChart() {
        const d = this.state.data;
        return Boolean(
            d && d.months && d.months.length && d.by_operating_unit && d.by_operating_unit.length
        );
    }

    monthKeyLabel(mk) {
        if (!mk || typeof mk !== "string" || mk.length < 7) {
            return mk || "";
        }
        const y = Number(mk.slice(0, 4));
        const m = Number(mk.slice(5, 7));
        if (!Number.isFinite(y) || !Number.isFinite(m)) {
            return mk;
        }
        const d = new Date(y, m - 1, 1);
        return d.toLocaleDateString(undefined, { month: "short", year: "2-digit" });
    }

    ouCellTonnes(ou, mk) {
        return Number(ou?.by_month?.[mk] || 0);
    }

    monthColTotal(mk) {
        const ous = this.state.data?.by_operating_unit || [];
        return ous.reduce((s, ou) => s + Number(ou.by_month?.[mk] || 0), 0);
    }

    monthOuStackBarPct(mk) {
        const d = this.state.data;
        if (!d?.months?.length || !d.by_operating_unit?.length) {
            return 0;
        }
        const totals = d.months.map((m) => this.monthColTotal(m));
        const maxM = Math.max(...totals, 1e-9);
        return Math.min(100, (this.monthColTotal(mk) / maxM) * 100);
    }

    monthOuStackSegPct(mk, ou) {
        const col = this.monthColTotal(mk) || 1e-9;
        const v = Number(ou?.by_month?.[mk] || 0);
        return Math.min(100, (v / col) * 100);
    }

    ouChartColorHex(ou) {
        const c = (ou && ou.chart_color) || "";
        const s = String(c).trim();
        return GHG_OU_CHART_HEX.test(s) ? s : "";
    }

    ouMixTowardWhite(hex, amount) {
        const h = hex.slice(1);
        const r = parseInt(h.slice(0, 2), 16);
        const g = parseInt(h.slice(2, 4), 16);
        const b = parseInt(h.slice(4, 6), 16);
        const mix = (x) => Math.round(x + (255 - x) * amount);
        return `rgb(${mix(r)},${mix(g)},${mix(b)})`;
    }

    ouBarFillStyle(ou) {
        const w = ou?.bar_pct ?? 0;
        const hex = this.ouChartColorHex(ou);
        if (hex) {
            const lighter = this.ouMixTowardWhite(hex, 0.28);
            return `width: ${w}%; background: linear-gradient(90deg, ${lighter}, ${hex});`;
        }
        return `width: ${w}%;`;
    }

    ouStackSegClass(ou, idx) {
        return this.ouChartColorHex(ou)
            ? "o_ghg_cat_kpi-ou-seg"
            : `o_ghg_cat_kpi-ou-seg o_ghg_cat_kpi-ou-seg--${Number(idx) % 12}`;
    }

    ouStackSegStyle(mk, ou) {
        const h = this.monthOuStackSegPct(mk, ou);
        const hex = this.ouChartColorHex(ou);
        if (hex) {
            const top = this.ouMixTowardWhite(hex, 0.42);
            return `height: ${h}%; background: linear-gradient(180deg, ${top}, ${hex});`;
        }
        return `height: ${h}%;`;
    }

    ouLegendRowClass(ou, idx) {
        return this.ouChartColorHex(ou)
            ? "o_ghg_cat_kpi-legend-item"
            : `o_ghg_cat_kpi-legend-item o_ghg_cat_kpi-ou-seg--${Number(idx) % 12}`;
    }

    ouLegendDotStyle(ou) {
        const hex = this.ouChartColorHex(ou);
        return hex ? `background-color: ${hex};` : "";
    }

    monthOuColTitle(mk) {
        return `${this.monthKeyLabel(mk)}: ${this.formatTonne(this.monthColTotal(mk))} t CO₂e`;
    }

    monthOuSegTitle(mk, ou) {
        return `${ou.name}: ${this.formatTonne(this.ouCellTonnes(ou, mk))} t CO₂e`;
    }

    /** Categories where extra series is shown as a doughnut beside month × OU (not stacked-by-month). */
    isDoughnutExtraCategory() {
        const c = (this.state.data?.category?.code || "").trim();
        return c === "1_2" || c === "3_5";
    }

    showSideBySideExtraDoughnutKpi() {
        return this.isDoughnutExtraCategory() && this.showMonthOuChart() && this.hasExtraSeries();
    }

    vehicleDoughnutSliceColors() {
        return [
            "#22c55e",
            "#4ade80",
            "#2dd4bf",
            "#84cc16",
            "#10b981",
            "#14b8a6",
            "#65a30d",
            "#22d3ee",
            "#16a34a",
            "#059669",
            "#0d9488",
            "#15803d",
        ];
    }

    vehicleDoughnutGradient() {
        const ex = this.state.data?.extra;
        if (!ex?.series?.length) {
            return "#e5e7eb";
        }
        const total =
            ex.series.reduce((s, ser) => s + Math.abs(Number(ser.total || 0)), 0) || 1e-9;
        const colors = this.vehicleDoughnutSliceColors();
        let start = 0;
        const parts = [];
        ex.series.forEach((ser, i) => {
            const deg = (Math.abs(Number(ser.total || 0)) / total) * 360;
            const end = start + deg;
            parts.push(`${colors[i % colors.length]} ${start}deg ${end}deg`);
            start = end;
        });
        return `conic-gradient(from -90deg, ${parts.join(", ")})`;
    }

    vehicleDoughnutRingStyle() {
        return `background: ${this.vehicleDoughnutGradient()}`;
    }

    vehicleDoughnutDotStyle(ix) {
        const colors = this.vehicleDoughnutSliceColors();
        const c = colors[ix % colors.length];
        return `background-color: ${c};`;
    }

    vehicleDoughnutTotal() {
        const ex = this.state.data?.extra;
        if (!ex?.series?.length) {
            return 0;
        }
        return ex.series.reduce((s, ser) => s + Number(ser.total || 0), 0);
    }
}

export class GhgCategoryEntryKpiBanner extends Component {
    static template = "ghg_base.GhgCategoryEntryKpiBanner";
    static components = { GhgCategoryEntryKpiContent };
    static props = {
        list: { type: Object },
    };

    get categoryId() {
        const raw = this.props.list?.context?.default_category_id;
        const n = Number(raw);
        return Number.isFinite(n) && n > 0 ? n : 0;
    }
}

const _lrComps = ListRenderer.components || {};
patch(ListRenderer, {
    components: {
        ..._lrComps,
        GhgCategoryEntryKpiBanner,
    },
});

export class GhgCategoryDashboardHub extends Component {
    static template = "ghg_base.GhgCategoryDashboardHub";
    static components = { GhgCategoryEntryKpiContent };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            categories: [],
            categoryId: null,
        });
        onWillStart(async () => {
            const rows = await this.orm.searchRead(
                "ghg.activity.category",
                [["active", "=", true], ["code", "!=", false]],
                ["id", "display_name", "code", "sequence", "section_id"],
                { order: "section_id,sequence,id", limit: 400 }
            );
            this.state.categories = rows;
            if (rows.length && !this.state.categoryId) {
                this.state.categoryId = rows[0].id;
            }
        });
    }

    onCategoryChange(ev) {
        const v = ev.target.value;
        this.state.categoryId = v ? Number(v) : null;
    }
}

registry.category("actions").add("ghg_base.GhgCategoryDashboardHub", GhgCategoryDashboardHub);
