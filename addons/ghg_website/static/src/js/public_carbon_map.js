/* global L */
(function () {
    function formatAddress(b) {
        if (b.address_display && String(b.address_display).trim()) {
            return String(b.address_display).trim();
        }
        const parts = [
            b.street,
            b.street2,
            [b.zip, b.city].filter(Boolean).join(" "),
            b.state_name,
            b.country_name,
        ].filter((p) => p && String(p).trim());
        return parts.length ? parts.join(", ") : "";
    }

    function popupHtml(b) {
        const addr = formatAddress(b);
        const fmt = (v) => (Number(v) || 0).toFixed(2);
        const lines = [
            `<strong>${escapeHtml(b.display_name || b.name || "")}</strong>`,
            `<div class="small text-muted mb-1">${escapeHtml(addr || "—")}</div>`,
            `<div class="small">Total: <strong>${fmt(b.tonne_total)}</strong> t CO₂e</div>`,
            `<div class="small">S1 ${fmt(b.tonne_scope1)} · S2 ${fmt(b.tonne_scope2)} · S3 ${fmt(b.tonne_scope3)}</div>`,
        ];
        if (b.latitude == null || b.longitude == null) {
            lines.push(
                '<p class="small text-warning mb-0 mt-1">Isi latitude/longitude pada kontak cabang agar titik muncul di peta.</p>'
            );
        }
        return `<div class="ghg-pub-carbon-popup">${lines.join("")}</div>`;
    }

    function escapeHtml(s) {
        const d = document.createElement("div");
        d.textContent = s;
        return d.innerHTML;
    }

    function boot() {
        const dataEl = document.getElementById("ghg-pub-carbon-map-data");
        const mapEl = document.getElementById("ghg-pub-carbon-map");
        if (!dataEl || !mapEl || typeof L === "undefined") {
            return;
        }
        let branches;
        try {
            branches = JSON.parse(dataEl.textContent || "[]");
        } catch (e) {
            return;
        }
        if (!Array.isArray(branches) || !branches.length) {
            mapEl.innerHTML =
                '<div class="d-flex align-items-center justify-content-center h-100 text-muted small p-3">Belum ada data cabang.</div>';
            return;
        }

        const withGeo = branches.filter(
            (b) =>
                b.latitude != null &&
                b.longitude != null &&
                !Number.isNaN(Number(b.latitude)) &&
                !Number.isNaN(Number(b.longitude))
        );

        const indoBounds = [
            [-12, 94],
            [8, 142],
        ];
        const map = L.map(mapEl, { scrollWheelZoom: false }).fitBounds(indoBounds);

        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: "&copy; OpenStreetMap",
            maxZoom: 19,
        }).addTo(map);

        const markers = [];
        for (const b of withGeo) {
            const lat = Number(b.latitude);
            const lng = Number(b.longitude);
            const m = L.circleMarker([lat, lng], {
                radius: 10,
                weight: 2,
                color: "#0c2b5c",
                fillColor: "#f5c542",
                fillOpacity: 0.9,
            }).addTo(map);
            m.bindPopup(popupHtml(b), { maxWidth: 280 });
            markers.push(m);
        }

        if (markers.length) {
            const group = L.featureGroup(markers);
            map.fitBounds(group.getBounds().pad(0.15));
        }

        setTimeout(() => map.invalidateSize(), 100);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();
