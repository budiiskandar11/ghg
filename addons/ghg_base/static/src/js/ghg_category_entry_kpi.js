/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { ListRenderer } from "@web/views/list/list_renderer";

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

    showMonthOuMatrix() {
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
