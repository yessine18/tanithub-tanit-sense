/* TanitHub × Tanit-Sense Control Tower & Live Real-Data Monitor */

const COLORS = {
  primary: "#141B34",
  secondary: "#C74D26",
  tertiary: "#0D7A6B",
  neutral: "#12141D",
  danger: "#C92A2A",
  slate: "#687189",
};

const VIEW_META = {
  overview: { eyebrow: "REAL-DATA MONITORING", title: "Executive Overview" },
  catalog: { eyebrow: "INVENTORY & PRICING DIAGNOSTICS", title: "Catalog & Stock Health" },
  orders: { eyebrow: "MAGASIN B2B FULFILLMENT", title: "Orders & Store Performance" },
  project: { eyebrow: "ENGINEERING CONTROL TOWER", title: "Project Progress & Lineage" },
};

const state = {
  snapshot: null,
  activeView: "overview",
  query: "",
};

const el = {
  container: document.getElementById("viewContainer"),
  search: document.getElementById("globalSearch"),
  refreshBtn: document.getElementById("refreshBtn"),
  exportBtn: document.getElementById("exportBtn"),
  syntheticBadge: document.getElementById("syntheticBadge"),
  dataWindowBadge: document.getElementById("dataWindowBadge"),
  quarantineBadge: document.getElementById("quarantineBadge"),
  lastSyncText: document.getElementById("lastSyncText"),
  viewEyebrow: document.getElementById("viewEyebrow"),
  viewHeading: document.getElementById("viewHeading"),
  tooltip: document.getElementById("chartTooltip"),
};

function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtInt(n) {
  return Number(n || 0).toLocaleString("en-US");
}

function fmtTnd(n) {
  return `${Number(n || 0).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} TND`;
}

function showTooltip(evt, html) {
  el.tooltip.innerHTML = html;
  el.tooltip.classList.remove("hidden");
  const x = Math.min(window.innerWidth - 270, evt.clientX + 14);
  const y = Math.min(window.innerHeight - 96, evt.clientY + 14);
  el.tooltip.style.left = `${Math.max(8, x)}px`;
  el.tooltip.style.top = `${Math.max(8, y)}px`;
}

function hideTooltip() {
  el.tooltip.classList.add("hidden");
}

function bindTooltipHandlers() {
  document.querySelectorAll("[data-tip]").forEach((node) => {
    node.addEventListener("mousemove", (evt) => {
      showTooltip(evt, node.getAttribute("data-tip") || "");
    });
    node.addEventListener("mouseleave", hideTooltip);
  });
}

function kpiTile({ kicker, title, value, progressPct, tone, footer, badgeText, badgeClass, iconSvg }) {
  return `
    <article class="card kpi-card card-pure">
      <div class="kpi-top">
        <div>
          <div class="card-kicker label-text">${esc(kicker)}</div>
          <h2 class="card-title headline-text">${esc(title)}</h2>
        </div>
        <div class="kpi-icon-well well-${esc(tone)}">${iconSvg}</div>
      </div>
      <div>
        <div class="kpi-value-row">
          <div class="kpi-value tabular">${value}</div>
          ${badgeText ? `<span class="badge ${esc(badgeClass || "badge-info")}">${esc(badgeText)}</span>` : ""}
        </div>
        <div class="bar-track">
          <div class="bar-fill fill-${esc(tone)}" style="width:${Math.min(100, Math.max(4, progressPct))}%"></div>
        </div>
      </div>
      <div class="kpi-sub">${esc(footer)}</div>
    </article>`;
}

function renderDonutChart(segments, centerLabel, centerValue) {
  const total = segments.reduce((acc, s) => acc + Math.max(0, s.value), 0);
  const size = 180;
  const cx = size / 2;
  const cy = size / 2;
  const r = 64;
  const strokeWidth = 22;
  const circumference = 2 * Math.PI * r;

  if (total <= 0) {
    return `<div class="kpi-sub">No observations available for this split.</div>`;
  }

  let offset = 0;
  const circles = segments
    .filter((s) => s.value > 0)
    .map((s) => {
      const frac = s.value / total;
      const dash = Math.max(1.5, frac * circumference);
      const pct = ((s.value / total) * 100).toFixed(1);
      const tip = `<strong>${esc(s.label)}</strong><br/>${fmtInt(s.value)} (${pct}%)`;
      const svgCircle = `
        <circle
          class="svg-slice"
          cx="${cx}" cy="${cy}" r="${r}"
          fill="transparent"
          stroke="${esc(s.color)}"
          stroke-width="${strokeWidth}"
          stroke-dasharray="${dash.toFixed(2)} ${circumference.toFixed(2)}"
          stroke-dashoffset="${(-offset).toFixed(2)}"
          transform="rotate(-90 ${cx} ${cy})"
          data-tip="${esc(tip)}"
        />`;
      offset += dash;
      return svgCircle;
    })
    .join("");

  const legend = segments
    .map((s) => {
      const pct = ((s.value / total) * 100).toFixed(1);
      return `
        <div class="legend-item">
          <span class="legend-left">
            <span class="legend-swatch" style="background:${esc(s.color)}"></span>
            <span>${esc(s.label)}</span>
          </span>
          <span class="tabular"><strong>${fmtInt(s.value)}</strong> · ${pct}%</span>
        </div>`;
    })
    .join("");

  return `
    <div class="donut-layout">
      <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" role="img" aria-label="${esc(centerLabel)}">
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="transparent" stroke="#ECEEF4" stroke-width="${strokeWidth}" />
        ${circles}
        <text x="${cx}" y="${cy - 4}" text-anchor="middle" font-family="Inter, sans-serif" font-size="21" font-weight="700" fill="${COLORS.primary}">${esc(centerValue)}</text>
        <text x="${cx}" y="${cy + 14}" text-anchor="middle" font-family="IBM Plex Sans, sans-serif" font-size="10" font-weight="700" fill="${COLORS.slate}">${esc(centerLabel)}</text>
      </svg>
      <div class="donut-legend">${legend}</div>
    </div>`;
}

function renderDailyVelocityChart(series) {
  if (!series || series.length === 0) {
    return `<p class="kpi-sub">No dated B2B order rows available yet.</p>`;
  }

  const w = 680;
  const h = 230;
  const padL = 48;
  const padR = 16;
  const padT = 18;
  const padB = 30;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;
  const maxTnd = Math.max(...series.map((d) => d.wholesale_tnd), 1);
  const slotW = chartW / series.length;
  const barW = Math.max(10, Math.min(34, slotW * 0.56));

  const gridLines = [0, 0.25, 0.5, 0.75, 1]
    .map((ratio) => {
      const y = padT + chartH - ratio * chartH;
      const val = Math.round(maxTnd * ratio);
      const label = val >= 1000 ? `${(val / 1000).toFixed(val % 1000 === 0 ? 0 : 1)}k` : String(val);
      return `
        <line x1="${padL}" y1="${y.toFixed(1)}" x2="${w - padR}" y2="${y.toFixed(1)}" stroke="#E6E9F2" stroke-dasharray="3 3" />
        <text x="${padL - 9}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="10.5" fill="${COLORS.slate}">${esc(label)}</text>`;
    })
    .join("");

  const coords = series.map((pt, idx) => {
    const cx = padL + idx * slotW + slotW / 2;
    const cy = padT + chartH - (pt.wholesale_tnd / maxTnd) * chartH;
    return { cx, cy, pt, idx };
  });

  const linePath = coords.map((c) => `${c.cx.toFixed(1)},${c.cy.toFixed(1)}`).join(" ");
  const baselineY = padT + chartH;
  const areaPoints = `${coords[0].cx.toFixed(1)},${baselineY.toFixed(1)} ${linePath} ${coords[coords.length - 1].cx.toFixed(1)},${baselineY.toFixed(1)}`;

  const barsAndDots = coords
    .map(({ cx, cy, pt, idx }) => {
      const x = cx - barW / 2;
      const bh = Math.max(3, baselineY - cy);
      const barColor = pt.stock_hold_orders > 0 ? COLORS.secondary : COLORS.primary;
      const tip = `
        <strong>${esc(pt.day)}</strong><br/>
        Wholesale: ${fmtTnd(pt.wholesale_tnd)}<br/>
        Units: ${fmtInt(pt.ordered_units)} (${pt.leaf_orders} leaf orders)<br/>
        Stock holds: ${pt.stock_hold_orders}`;
      const showLabel = series.length <= 12 || idx % Math.ceil(series.length / 8) === 0;
      return `
        <rect
          class="svg-slice"
          x="${x.toFixed(1)}" y="${cy.toFixed(1)}"
          width="${barW.toFixed(1)}" height="${bh.toFixed(1)}"
          rx="6"
          fill="${barColor}"
          opacity="0.92"
          data-tip="${esc(tip)}"
        />
        <circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="3.8" fill="#FFFFFF" stroke="${COLORS.tertiary}" stroke-width="2" />
        ${
          showLabel
            ? `<text x="${cx.toFixed(1)}" y="${h - 8}" text-anchor="middle" font-size="10.5" fill="${COLORS.slate}">${esc(pt.day.slice(5))}</text>`
            : ""
        }`;
    })
    .join("");

  return `
    <div class="chart-wrap">
      <svg viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Daily B2B wholesale velocity chart">
        <defs>
          <linearGradient id="velocityAreaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="${COLORS.tertiary}" stop-opacity="0.18" />
            <stop offset="100%" stop-color="${COLORS.tertiary}" stop-opacity="0.0" />
          </linearGradient>
        </defs>
        ${gridLines}
        <polygon points="${areaPoints}" fill="url(#velocityAreaGrad)" />
        ${barsAndDots}
        <polyline fill="none" stroke="${COLORS.tertiary}" stroke-width="2.2" points="${linePath}" />
      </svg>
    </div>`;
}

function renderHorizontalBars(items, valueFormatter = fmtInt) {
  if (!items || items.length === 0) {
    return `<p class="kpi-sub">No matching records.</p>`;
  }
  const maxVal = Math.max(...items.map((i) => i.value), 1);
  return `
    <div class="multi-bars">
      ${items
        .map((item) => {
          const pct = Math.max(2, (item.value / maxVal) * 100);
          const fillClass = `fill-${item.tone || "primary"}`;
          const tip = `<strong>${esc(item.label)}</strong><br/>${esc(valueFormatter(item.value))}${item.hint ? `<br/>${esc(item.hint)}` : ""}`;
          return `
            <div class="bar-row" data-tip="${esc(tip)}">
              <div class="bar-meta">
                <span>${esc(item.label)}</span>
                <span class="tabular">${esc(valueFormatter(item.value))}</span>
              </div>
              <div class="bar-track">
                <div class="bar-fill ${fillClass}" style="width:${pct.toFixed(1)}%"></div>
              </div>
            </div>`;
        })
        .join("")}
    </div>`;
}

function renderMilestones(milestones) {
  return `
    <div class="milestone-grid">
      ${milestones
        .map((m, idx) => {
          const codeBadgeClass = m.code_status === "COMPLETE" ? "badge-ok" : "badge-warn";
          const dataBadgeClass =
            m.data_status === "REAL_DATA_ACTIVE"
              ? "badge-ok"
              : m.data_status === "READY_LOCAL_MOCKED"
              ? "badge-info"
              : "badge-warn";
          const fillTone = m.completion_pct >= 85 ? "tertiary" : m.completion_pct >= 60 ? "primary" : "secondary";
          const spanClass = idx === milestones.length - 1 && milestones.length % 2 === 1 ? "milestone-span" : "";
          return `
            <div class="milestone-item ${spanClass}">
              <div class="milestone-top">
                <div class="milestone-name">
                  <span class="code-badge">${esc(m.code)}</span>
                  <span>${esc(m.title)}</span>
                </div>
                <span class="tabular" style="font-weight:700;color:var(--primary)">${m.completion_pct}%</span>
              </div>
              <div class="bar-track">
                <div class="bar-fill fill-${fillTone}" style="width:${m.completion_pct}%"></div>
              </div>
              <div class="kpi-sub">${esc(m.summary)}</div>
              <div class="status-pill-group">
                <span class="badge ${codeBadgeClass}">Code: ${esc(m.code_status)}</span>
                <span class="badge ${dataBadgeClass}">${esc(m.data_status.replace(/_/g, " "))}</span>
              </div>
            </div>`;
        })
        .join("")}
    </div>`;
}

function renderOverview(snap) {
  const cat = snap.catalog_health;
  const ops = snap.b2b_operations;
  const ext = snap.extended_analytics;
  const totalPhysStock = cat
    ? cat.total_physical_units_depot_150 + cat.total_physical_units_depot_111
    : 0;

  const knownOrderCount = ops
    ? ops.erp_synced_leaf_count +
      ops.stock_hold_leaf_count +
      ops.master_rejected_leaf_count +
      ops.pending_master_leaf_count
    : 0;
  const otherOrderCount = ops ? Math.max(0, ops.clean_leaf_orders - knownOrderCount) : 0;

  const orderStatusDonut = ops
    ? renderDonutChart(
        [
          { label: "ERP Synced", value: ops.erp_synced_leaf_count, color: COLORS.tertiary },
          { label: "Stock Hold", value: ops.stock_hold_leaf_count, color: COLORS.secondary },
          { label: "Master Rejected", value: ops.master_rejected_leaf_count, color: COLORS.danger },
          { label: "Pending Master", value: ops.pending_master_leaf_count, color: COLORS.primary },
          ...(otherOrderCount > 0
            ? [{ label: "In Review / Other", value: otherOrderCount, color: COLORS.slate }]
            : []),
        ],
        "LEAF ORDERS",
        fmtInt(ops.clean_leaf_orders)
      )
    : `<p class="kpi-sub">Processed B2B orders missing.</p>`;

  const familyColors = [COLORS.primary, COLORS.tertiary, COLORS.secondary, COLORS.neutral, COLORS.slate];
  const familyEntries = ops
    ? Object.entries(ops.family_units_mix).map(([label, value], idx) => ({
        label,
        value,
        color: familyColors[idx % familyColors.length],
      }))
    : [];
  const familyDonut = ops
    ? renderDonutChart(familyEntries, "ORDERED UNITS", fmtInt(ops.total_ordered_units))
    : "";

  const depotBars = ext
    ? renderHorizontalBars([
        { label: "Depot 150 — Physical Stock", value: ext.depot_stock_comparison.physical_150, tone: "primary" },
        { label: "Depot 111 — Physical Stock", value: ext.depot_stock_comparison.physical_111, tone: "tertiary" },
        { label: "Depot 150 — Virtual Pipeline", value: ext.depot_stock_comparison.virtual_150, tone: "secondary" },
        { label: "Depot 111 — Virtual Pipeline", value: ext.depot_stock_comparison.virtual_111, tone: "neutral" },
      ])
    : "";

  return `
    <section class="grid-4">
      ${kpiTile({
        kicker: "REAL DATA CORPUS",
        title: "Cleaned Rows",
        value: fmtInt(snap.total_processed_rows),
        progressPct: 100,
        tone: "tertiary",
        badgeText: `${snap.real_data_files.length} files`,
        badgeClass: "badge-ok",
        footer: `${fmtInt(snap.total_quarantine_rows)} quarantined · ${snap.synthetic_files_present} synthetic CSVs`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>`,
      })}
      ${kpiTile({
        kicker: "B2B WHOLESALE",
        title: "Leaf Order Volume",
        value: ops ? `${Number(ops.total_wholesale_tnd || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}<span class="kpi-unit">TND</span>` : `0.00<span class="kpi-unit">TND</span>`,
        progressPct: ops ? Math.round((ops.erp_synced_leaf_count / Math.max(ops.clean_leaf_orders, 1)) * 100) : 0,
        tone: "secondary",
        badgeText: `${ops ? fmtInt(ops.clean_leaf_orders) : 0} orders`,
        badgeClass: "badge-info",
        footer: ops ? `${fmtInt(ops.total_ordered_units)} units · ${ops.unique_skus_ordered} parent SKUs` : "No order data",
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/></svg>`,
      })}
      ${kpiTile({
        kicker: "CATALOG & STOCK",
        title: "Physical Units",
        value: fmtInt(totalPhysStock),
        progressPct: cat ? Math.round((cat.instock_variations / Math.max(cat.total_variations, 1)) * 100) : 0,
        tone: "primary",
        badgeText: cat ? `${cat.negative_margin_products_count} loss SKU` : "—",
        badgeClass: cat && cat.negative_margin_products_count > 0 ? "badge-danger" : "badge-ok",
        footer: cat ? `${fmtInt(cat.instock_variations)} in stock · Avg margin ${cat.gross_margin_avg_pct}%` : "—",
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>`,
      })}
      ${kpiTile({
        kicker: "SYSTEM TELEMETRY",
        title: "Code & Verification",
        value: `${fmtInt(snap.total_src_lines)}<span class="kpi-unit">LOC</span>`,
        progressPct: 92,
        tone: "neutral",
        badgeText: `${snap.test_inventory.total_test_functions} tests`,
        badgeClass: "badge-ok",
        footer: `${snap.total_src_files} modules · ${snap.adr_documents.length} ADRs · ${snap.skills_count} skills`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>`,
      })}
    </section>

    <section class="grid-2-1">
      <article class="card bento-card card-pure">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">REAL TIME SERIES · ORDERS_B2B_CLEAN</div>
            <h2 class="card-title headline-text">Daily B2B Wholesale Velocity (TND)</h2>
          </div>
          <div class="chart-legend-inline">
            <span class="legend-dot-item"><span class="legend-dot" style="background:${COLORS.primary}"></span>Clean Day</span>
            <span class="legend-dot-item"><span class="legend-dot" style="background:${COLORS.secondary}"></span>Stock Hold</span>
            <span class="legend-dot-item"><span class="legend-dot" style="background:${COLORS.tertiary}"></span>TND Trend</span>
          </div>
        </div>
        ${renderDailyVelocityChart(ext ? ext.daily_order_series : [])}
      </article>

      <article class="card bento-card">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">WORKFLOW EXECUTION</div>
            <h2 class="card-title headline-text">Leaf Order Status Mix</h2>
          </div>
        </div>
        ${orderStatusDonut}
      </article>
    </section>

    <section class="grid-2-1">
      <article class="card bento-card">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">DELIVERY TRACKER · M0 THROUGH M4</div>
            <h2 class="card-title headline-text">What We Built &amp; Next Real-Data Gates</h2>
          </div>
          <span class="badge badge-info">${snap.milestones.length} milestones</span>
        </div>
        ${renderMilestones(snap.milestones)}
      </article>

      <div style="display:flex;flex-direction:column;gap:16px;">
        <article class="card bento-card card-pure">
          <div class="card-head">
            <div>
              <div class="card-kicker label-text">DEMAND DISTRIBUTION</div>
              <h2 class="card-title headline-text">Ordered Units by Family</h2>
            </div>
          </div>
          ${familyDonut}
        </article>

        <article class="card bento-card">
          <div class="card-head">
            <div>
              <div class="card-kicker label-text">WAREHOUSE STOCK SPLIT</div>
              <h2 class="card-title headline-text">Depot 150 vs. Depot 111</h2>
            </div>
          </div>
          ${depotBars}
        </article>
      </div>
    </section>`;
}

function renderCatalogView(snap) {
  const cat = snap.catalog_health;
  const ext = snap.extended_analytics;
  if (!cat) {
    return `<article class="card bento-card"><p>Processed catalog files not present.</p></article>`;
  }

  const q = state.query.trim().toLowerCase();
  const filteredAnomalies = cat.top_negative_margin_skus.filter((item) =>
    !q ||
    item.parent_sku.toLowerCase().includes(q) ||
    item.title.toLowerCase().includes(q) ||
    item.famille.toLowerCase().includes(q)
  );

  const flagBars = Object.entries(cat.variation_quality_flag_counts)
    .filter(([label]) => !q || label.toLowerCase().includes(q))
    .slice(0, 10)
    .map(([label, value], idx) => ({
      label,
      value,
      tone: idx === 0 ? "danger" : idx < 3 ? "secondary" : "primary",
    }));

  const marginItems = ext
    ? ext.margin_buckets.map((b) => ({ label: b.label, value: b.count, tone: b.tone }))
    : [];

  const availabilityDonut = renderDonutChart(
    [
      { label: "INSTOCK Variations", value: cat.instock_variations, color: COLORS.tertiary },
      { label: "OUTOFSTOCK Variations", value: cat.outofstock_variations, color: COLORS.secondary },
    ],
    "VARIATIONS",
    fmtInt(cat.total_variations)
  );

  return `
    <section class="grid-4">
      ${kpiTile({
        kicker: "PARENT CATALOG",
        title: "Total Styles",
        value: fmtInt(cat.total_products),
        progressPct: Math.round((cat.active_products / Math.max(cat.total_products, 1)) * 100),
        tone: "primary",
        badgeText: `${cat.active_products} active`,
        badgeClass: "badge-info",
        footer: `${fmtInt(cat.inactive_products)} inactive parent SKUs`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/></svg>`,
      })}
      ${kpiTile({
        kicker: "CLEAN SELLABLE",
        title: "Ready Variations",
        value: fmtInt(cat.sellable_consistent_variations),
        progressPct: Math.round((cat.sellable_consistent_variations / Math.max(cat.total_variations, 1)) * 100),
        tone: "tertiary",
        badgeText: `${((cat.sellable_consistent_variations / Math.max(cat.total_variations, 1)) * 100).toFixed(1)}%`,
        badgeClass: "badge-ok",
        footer: `Out of ${fmtInt(cat.total_variations)} total size/color SKUs`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>`,
      })}
      ${kpiTile({
        kicker: "WHOLESALE PRICING",
        title: "Avg Gross Margin",
        value: `${cat.gross_margin_avg_pct}%`,
        progressPct: Math.round(cat.gross_margin_avg_pct),
        tone: "secondary",
        badgeText: `${cat.negative_margin_products_count} loss`,
        badgeClass: cat.negative_margin_products_count > 0 ? "badge-danger" : "badge-ok",
        footer: `Range: ${cat.gross_margin_min_pct}% min → ${cat.gross_margin_max_pct}% max`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>`,
      })}
      ${kpiTile({
        kicker: "WAREHOUSE UNITS",
        title: "Depot Physical Total",
        value: fmtInt(cat.total_physical_units_depot_150 + cat.total_physical_units_depot_111),
        progressPct: 53,
        tone: "neutral",
        badgeText: "2 depots",
        badgeClass: "badge-info",
        footer: `Depot 150: ${fmtInt(cat.total_physical_units_depot_150)} · Depot 111: ${fmtInt(cat.total_physical_units_depot_111)}`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>`,
      })}
    </section>

    <section class="grid-2">
      <article class="card bento-card card-pure">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">PRICING DISTRIBUTION</div>
            <h2 class="card-title headline-text">Product Gross Margin Histogram</h2>
          </div>
          <span class="badge ${cat.negative_margin_products_count > 0 ? "badge-danger" : "badge-ok"}">${cat.negative_margin_products_count} negative</span>
        </div>
        ${renderHorizontalBars(marginItems)}
      </article>

      <article class="card bento-card">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">INVENTORY AVAILABILITY</div>
            <h2 class="card-title headline-text">Variation Stock Status</h2>
          </div>
        </div>
        ${availabilityDonut}
      </article>
    </section>

    <section class="grid-2">
      <article class="card bento-card">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">DATA HYGIENE DIAGNOSTICS</div>
            <h2 class="card-title headline-text">Variation Quality Defects</h2>
          </div>
          <span class="badge badge-warn">${Object.keys(cat.variation_quality_flag_counts).length} flag types</span>
        </div>
        ${renderHorizontalBars(flagBars)}
      </article>

      <article class="card bento-card card-pure">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">TAXONOMY COVERAGE</div>
            <h2 class="card-title headline-text">Parent Catalog by Family</h2>
          </div>
        </div>
        ${renderHorizontalBars(
          Object.entries(cat.product_family_counts).map(([label, value], idx) => ({
            label,
            value,
            tone: idx === 0 ? "primary" : idx === 1 ? "tertiary" : "secondary",
          }))
        )}
      </article>
    </section>

    <article class="card bento-card card-pure">
      <div class="card-head">
        <div>
          <div class="card-kicker label-text">MERCHANDISING ACTION QUEUE</div>
          <h2 class="card-title headline-text">Negative Gross-Margin Parent SKUs (B2B Price &lt; Negoce)</h2>
        </div>
        <span class="badge badge-danger">${filteredAnomalies.length} shown</span>
      </div>
      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th>Parent SKU</th>
              <th>Title</th>
              <th>Family</th>
              <th>Status</th>
              <th>B2B Price</th>
              <th>Prix Negoce</th>
              <th>Gross Margin</th>
            </tr>
          </thead>
          <tbody>
            ${
              filteredAnomalies.length === 0
                ? `<tr><td colspan="7" class="kpi-sub">No negative-margin SKUs match the current filter.</td></tr>`
                : filteredAnomalies
                    .map(
                      (row) => `
                  <tr>
                    <td class="mono"><strong>${esc(row.parent_sku)}</strong></td>
                    <td>${esc(row.title)}</td>
                    <td>${esc(row.famille)}</td>
                    <td><span class="badge badge-info">${esc(row.status)}</span></td>
                    <td class="tabular">${fmtTnd(row.current_price_tnd)}</td>
                    <td class="tabular">${fmtTnd(row.prix_negoce_tnd)}</td>
                    <td class="tabular"><span class="badge badge-danger">${row.gross_margin_pct}%</span></td>
                  </tr>`
                    )
                    .join("")
            }
          </tbody>
        </table>
      </div>
    </article>`;
}

function renderOrdersView(snap) {
  const ops = snap.b2b_operations;
  const ext = snap.extended_analytics;
  if (!ops) {
    return `<article class="card bento-card"><p>Processed B2B order files not present.</p></article>`;
  }

  const q = state.query.trim().toLowerCase();
  const stores = ops.store_summaries.filter(
    (s) => !q || s.shop_name.toLowerCase().includes(q) || s.code_erp.toLowerCase().includes(q)
  );
  const skus = ops.top_ordered_skus.filter(
    (k) =>
      !q ||
      k.parent_sku.toLowerCase().includes(q) ||
      k.title.toLowerCase().includes(q) ||
      k.famille.toLowerCase().includes(q)
  );

  const fulfillmentDonut = ext
    ? renderDonutChart(
        [
          { label: "Colis (Box Pack)", value: ext.colis_vs_reassort_units.colis, color: COLORS.primary },
          { label: "Reassort (Single Pick)", value: ext.colis_vs_reassort_units.reassort, color: COLORS.secondary },
        ],
        "MODE UNITS",
        fmtInt(ext.colis_vs_reassort_units.colis + ext.colis_vs_reassort_units.reassort)
      )
    : "";

  const seasonBars = ext
    ? renderHorizontalBars(
        ext.season_units_mix.map((s) => ({ label: s.label, value: s.count, tone: s.tone }))
      )
    : "";

  const storeBars = renderHorizontalBars(
    stores.slice(0, 8).map((s, idx) => ({
      label: `${s.shop_name} (${s.code_erp || s.shop_id})`,
      value: s.total_tnd,
      tone: idx === 0 ? "primary" : s.on_hold_stock > 0 ? "secondary" : "tertiary",
      hint: `${fmtInt(s.ordered_units)} units · ${s.erp_synced} ERP synced · ${s.on_hold_stock} holds`,
    })),
    fmtTnd
  );

  return `
    <section class="grid-4">
      ${kpiTile({
        kicker: "ORDER TOPOLOGY",
        title: "Root → Leaf Splits",
        value: `${ops.clean_root_orders} → ${ops.clean_leaf_orders}`,
        progressPct: 100,
        tone: "primary",
        badgeText: `${ops.duplicate_order_number_rows} split rows`,
        badgeClass: "badge-info",
        footer: "Depot & store stock splits resolved cleanly",
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/></svg>`,
      })}
      ${kpiTile({
        kicker: "APPROVAL SPEED",
        title: "Master Latency",
        value: `${ops.median_master_approval_minutes ?? "—"} min`,
        progressPct: 75,
        tone: "secondary",
        badgeText: "Median",
        badgeClass: "badge-warn",
        footer: "Human approval turnaround time",
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>`,
      })}
      ${kpiTile({
        kicker: "ERP SYNC LAG",
        title: "Sync Speed",
        value: `${ops.median_erp_sync_seconds ?? "—"} sec`,
        progressPct: Math.round((ops.erp_synced_leaf_count / Math.max(ops.clean_leaf_orders, 1)) * 100),
        tone: "tertiary",
        badgeText: `${ops.erp_synced_leaf_count}/${ops.clean_leaf_orders}`,
        badgeClass: "badge-ok",
        footer: "Leaf orders pushed cleanly to ERP",
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>`,
      })}
      ${kpiTile({
        kicker: "ASSORTMENT DEPTH",
        title: "Ordered Catalog",
        value: `${ops.unique_skus_ordered} SKUs`,
        progressPct: 68,
        tone: "neutral",
        badgeText: `${ops.unique_eans_ordered} EANs`,
        badgeClass: "badge-info",
        footer: `${ops.colis_lines_count} colis vs ${ops.reassort_lines_count} reassort lines`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="16" rx="2"/></svg>`,
      })}
    </section>

    <section class="grid-2-1">
      <article class="card bento-card card-pure">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">RETAILER STORE LEADERBOARD</div>
            <h2 class="card-title headline-text">Wholesale Spend by Magasin (TND)</h2>
          </div>
          <span class="badge badge-info">${stores.length} stores</span>
        </div>
        ${storeBars}
      </article>

      <div style="display:flex;flex-direction:column;gap:16px;">
        <article class="card bento-card">
          <div class="card-head">
            <div>
              <div class="card-kicker label-text">REPLENISHMENT MODE</div>
              <h2 class="card-title headline-text">Colis vs. Reassort Units</h2>
            </div>
          </div>
          ${fulfillmentDonut}
        </article>

        <article class="card bento-card card-pure">
          <div class="card-head">
            <div>
              <div class="card-kicker label-text">SEASON DEMAND MIX</div>
              <h2 class="card-title headline-text">Ordered Units by Season Code</h2>
            </div>
          </div>
          ${seasonBars}
        </article>
      </div>
    </section>

    <section class="grid-2">
      <article class="card bento-card card-pure">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">MAGASIN EXECUTION LEDGER</div>
            <h2 class="card-title headline-text">Store Fulfillment Summary</h2>
          </div>
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Store</th>
                <th>ERP</th>
                <th>Leaf</th>
                <th>Synced</th>
                <th>Hold</th>
                <th>Units</th>
                <th>Total TND</th>
              </tr>
            </thead>
            <tbody>
              ${stores
                .map(
                  (s) => `
                <tr>
                  <td><strong>${esc(s.shop_name)}</strong></td>
                  <td class="mono">${esc(s.code_erp)}</td>
                  <td class="tabular">${s.leaf_orders}</td>
                  <td class="tabular"><span class="badge badge-ok">${s.erp_synced}</span></td>
                  <td class="tabular">${s.on_hold_stock > 0 ? `<span class="badge badge-warn">${s.on_hold_stock}</span>` : "0"}</td>
                  <td class="tabular">${fmtInt(s.ordered_units)}</td>
                  <td class="tabular"><strong>${fmtTnd(s.total_tnd)}</strong></td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </article>

      <article class="card bento-card card-pure">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">TOP MOVING STYLES</div>
            <h2 class="card-title headline-text">Top Ordered Parent SKUs</h2>
          </div>
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Parent SKU</th>
                <th>Product</th>
                <th>Family</th>
                <th>Colis</th>
                <th>Reassort</th>
                <th>Units</th>
                <th>Total TND</th>
              </tr>
            </thead>
            <tbody>
              ${skus
                .map(
                  (k) => `
                <tr>
                  <td class="mono"><strong>${esc(k.parent_sku)}</strong></td>
                  <td>${esc(k.title)}</td>
                  <td>${esc(k.famille)}</td>
                  <td class="tabular">${fmtInt(k.colis_units)}</td>
                  <td class="tabular">${fmtInt(k.reassort_units)}</td>
                  <td class="tabular"><strong>${fmtInt(k.ordered_units)}</strong></td>
                  <td class="tabular">${fmtTnd(k.total_tnd)}</td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </article>
    </section>`;
}

function renderProjectMonitorView(snap) {
  const q = state.query.trim().toLowerCase();
  const dataFiles = snap.real_data_files.filter(
    (f) => !q || f.filename.toLowerCase().includes(q) || f.layer.toLowerCase().includes(q)
  );
  const codePkgs = snap.code_packages.filter((p) => !q || p.package.toLowerCase().includes(q));
  const adrs = snap.adr_documents.filter((a) => !q || a.toLowerCase().includes(q));

  const codeBars = renderHorizontalBars(
    codePkgs.map((p, idx) => ({
      label: `tanit_sense.${p.package} (${p.file_count} files)`,
      value: p.line_count,
      tone: idx % 3 === 0 ? "primary" : idx % 3 === 1 ? "tertiary" : "secondary",
    })),
    (v) => `${fmtInt(v)} LOC`
  );

  const testDonut = renderDonutChart(
    [
      { label: `Unit Tests (${snap.test_inventory.unit_files} files)`, value: snap.test_inventory.unit_test_functions, color: COLORS.tertiary },
      { label: `Integration Tests (${snap.test_inventory.integration_files} files)`, value: snap.test_inventory.integration_test_functions, color: COLORS.primary },
    ],
    "TEST CASES",
    fmtInt(snap.test_inventory.total_test_functions)
  );

  return `
    <section class="grid-4">
      ${kpiTile({
        kicker: "SYNTHETIC GUARD",
        title: "Real-Data Rule",
        value: snap.synthetic_files_present === 0 ? "CLEAN (0)" : `${snap.synthetic_files_present} FILES`,
        progressPct: 100,
        tone: "tertiary",
        badgeText: "Enforced",
        badgeClass: snap.synthetic_files_present === 0 ? "badge-ok" : "badge-danger",
        footer: "Zero synthetic CSVs allowed in data/",
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
      })}
      ${kpiTile({
        kicker: "PYTHON SOURCE",
        title: "Backend LOC",
        value: fmtInt(snap.total_src_lines),
        progressPct: 90,
        tone: "primary",
        badgeText: `${snap.total_src_files} modules`,
        badgeClass: "badge-info",
        footer: `Organized across ${snap.code_packages.length} domain/infra layers`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>`,
      })}
      ${kpiTile({
        kicker: "AUTOMATED QA",
        title: "Test Cases",
        value: fmtInt(snap.test_inventory.total_test_functions),
        progressPct: 94,
        tone: "tertiary",
        badgeText: `${snap.test_inventory.unit_files + snap.test_inventory.integration_files} suites`,
        badgeClass: "badge-ok",
        footer: `${snap.test_inventory.unit_test_functions} unit · ${snap.test_inventory.integration_test_functions} integration`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>`,
      })}
      ${kpiTile({
        kicker: "GOVERNANCE",
        title: "Architecture Specs",
        value: `${snap.adr_documents.length} ADRs`,
        progressPct: 100,
        tone: "secondary",
        badgeText: `${snap.skills_count} skills`,
        badgeClass: "badge-warn",
        footer: `${snap.agent_profiles_count} specialist role profiles active`,
        iconSvg: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/></svg>`,
      })}
    </section>

    <section class="grid-2">
      <article class="card bento-card card-pure">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">MODULAR MONOLITH INVENTORY</div>
            <h2 class="card-title headline-text">Source Lines of Code by Layer</h2>
          </div>
        </div>
        ${codeBars}
      </article>

      <article class="card bento-card">
        <div class="card-head">
          <div>
            <div class="card-kicker label-text">VERIFICATION &amp; ADRS</div>
            <h2 class="card-title headline-text">Test Distribution &amp; Architecture Decisions</h2>
          </div>
        </div>
        ${testDonut}
        <div class="status-pill-group" style="margin-top:6px;">
          ${adrs.map((adr) => `<span class="badge badge-info">${esc(adr.replace(".md", ""))}</span>`).join("")}
        </div>
      </article>
    </section>

    <article class="card bento-card card-pure">
      <div class="card-head">
        <div>
          <div class="card-kicker label-text">DATA LINEAGE &amp; QUARANTINE MONITOR</div>
          <h2 class="card-title headline-text">Real Workspace Data Inventory (data/intake · processed · quarantine)</h2>
        </div>
        <span class="badge badge-ok">${dataFiles.length} real files</span>
      </div>
      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th>Layer</th>
              <th>Filename</th>
              <th>Rows</th>
              <th>Columns</th>
              <th>Size</th>
            </tr>
          </thead>
          <tbody>
            ${dataFiles
              .map((f) => {
                const badgeCls =
                  f.layer === "processed"
                    ? "badge-ok"
                    : f.layer === "quarantine"
                    ? "badge-warn"
                    : "badge-info";
                return `
                  <tr>
                    <td><span class="badge ${badgeCls}">${esc(f.layer.toUpperCase())}</span></td>
                    <td class="mono">${esc(f.filename)}</td>
                    <td class="tabular">${f.row_count !== null ? fmtInt(f.row_count) : "binary (.xlsx)"}</td>
                    <td class="tabular">${f.column_count !== null ? f.column_count : "—"}</td>
                    <td class="tabular">${f.size_kb.toFixed(1)} KB</td>
                  </tr>`;
              })
              .join("")}
          </tbody>
        </table>
      </div>
    </article>`;
}

function renderActiveView() {
  const snap = state.snapshot;
  if (!snap) return;

  const meta = VIEW_META[state.activeView] || VIEW_META.overview;
  el.viewEyebrow.textContent = meta.eyebrow;
  el.viewHeading.textContent = meta.title;

  el.syntheticBadge.textContent =
    snap.synthetic_files_present === 0
      ? "0 Synthetic CSVs · Real Only"
      : `${snap.synthetic_files_present} Synthetic CSVs Detected`;

  const ops = snap.b2b_operations;
  el.dataWindowBadge.textContent = ops
    ? `Window: ${ops.date_window_start} → ${ops.date_window_end}`
    : "Window: Unavailable";

  el.quarantineBadge.textContent = `Quarantine: ${fmtInt(snap.total_quarantine_rows)} rows`;
  el.lastSyncText.textContent = `Synced ${new Date(snap.generated_at).toLocaleTimeString()}`;

  if (state.activeView === "overview") {
    el.container.innerHTML = renderOverview(snap);
  } else if (state.activeView === "catalog") {
    el.container.innerHTML = renderCatalogView(snap);
  } else if (state.activeView === "orders") {
    el.container.innerHTML = renderOrdersView(snap);
  } else {
    el.container.innerHTML = renderProjectMonitorView(snap);
  }

  bindTooltipHandlers();
}

function switchView(viewName) {
  state.activeView = viewName;
  document.querySelectorAll(".nav-item, .mob-pill").forEach((btn) => {
    btn.classList.toggle("active", btn.getAttribute("data-view") === viewName);
  });
  renderActiveView();
}

async function fetchSnapshot() {
  try {
    el.refreshBtn.disabled = true;
    el.refreshBtn.textContent = "Syncing...";
    const res = await fetch("/api/v1/monitor/overview", { cache: "no-store" });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    state.snapshot = await res.json();
    renderActiveView();
  } catch (err) {
    el.container.innerHTML = `
      <article class="card bento-card">
        <h2 class="card-title" style="color:var(--danger)">Unable to load monitoring telemetry</h2>
        <p class="kpi-sub">${esc(err.message)}</p>
      </article>`;
  } finally {
    el.refreshBtn.disabled = false;
    el.refreshBtn.textContent = "Refresh";
  }
}

document.querySelectorAll(".nav-item, .mob-pill").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.getAttribute("data-view")));
});

document.querySelectorAll("[data-jump]").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.getAttribute("data-jump")));
});

el.search.addEventListener("input", (evt) => {
  state.query = evt.target.value || "";
  renderActiveView();
});

el.refreshBtn.addEventListener("click", fetchSnapshot);

el.exportBtn.addEventListener("click", () => {
  if (!state.snapshot) return;
  const blob = new Blob([JSON.stringify(state.snapshot, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `tanit-sense-monitor-${new Date().toISOString().slice(0, 10)}.json`;
  link.click();
  URL.revokeObjectURL(url);
});

fetchSnapshot();
