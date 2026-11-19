---
name: tanit-sense-ai-cart-analytics-ux
description: Design or review TanitHub store-manager analytics, XAI visualizations, conversational insights, alerts, and AI-assisted replenishment carts. Use for dashboard information architecture, chart semantics, cart states, constraint-aware editing, overrides, accessibility, or visual QA. Excludes marketing pages and autonomous checkout.
color: "#3949AB"
tags:
  - skill
  - role/product-analytics-ux-engineer
  - domain/analytics
  - domain/ux
---

# AI-Assisted Cart and Analytics UX

## Experience objective

Help a store manager understand what changed, why it matters, what the system recommends, what constraints apply, and what action is required. Keep the evidence and decision in one coherent flow.

## Analytics pattern

Define the decision and metric semantics before choosing a chart. Every visual must expose units, time range, filters, freshness, source, uncertainty, and empty or partial-data states. Distinguish BI baseline, platform adjustment, final hybrid result, observed platform facts, external evidence, and LLM explanation.

Support tenant-safe filters, drill-down, comparisons, evidence inspection, and conversational questions grounded in the active data slice. Conversational answers must echo the relevant filters, timestamps, and evidence references.

## XAI presentation

- Show the forecast interval before detailed feature attribution.
- Present positive and negative drivers with direction, magnitude, baseline, and units.
- Label anomalies, cold-start conditions, stale inputs, and conflicting evidence.
- Use plain language alongside the underlying numerical evidence.
- Avoid causal language when the evidence is correlational.

## Cart pattern

Each recommended line shows product, proposed quantity, forecast coverage, confidence, important drivers, MOQ, pack multiple, supplier availability, delivery window, unit price, landed cost, and constraint warnings.

Managers can accept, edit, remove, reject, snooze, or override a line. Recalculate constraint effects immediately after edits. Require a final summary and explicit approval before submission. Capture structured override reasons and preserve the original recommendation for audit.

## States and accessibility

Design loading, no-data, partial-data, stale, cold-start, conflict, error, offline-LLM, pending-approval, price-changed, submitted, and duplicate-action states. Do not rely on color alone. Preserve keyboard navigation, readable focus, screen-reader labels, responsive layouts, and text alternatives for critical chart evidence.

## Open-source guidance

The skill adapts decision-first dashboarding and evidence-first chart guidance from OpenAI's open-source dashboard and visualization skills. Apache Superset is a BI interaction benchmark, Apache ECharts is a proposed charting option, and Carbon supplies accessible enterprise patterns. Read [the open-source foundation registry](../../references/open-source-foundations.md) before selecting implementation frameworks.

## Validation

Verify semantic correctness, filters, responsive behavior, keyboard paths, chart accessibility, cart calculations, stale-price revalidation, concurrency, visual regression, exports, and consistency between charts and conversational answers.

## Handoffs

- [Hybrid Forecast and XAI Engineer](../../profiles/forecasting_ml_engineer.md) defines evidence semantics.
- [Alert Automation Engineer](../../profiles/alert_automation_engineer.md) defines alert priority and lifecycle.
- [Backend Engineer](../../profiles/backend_engineer.md) supplies typed APIs and revalidation.
- [QA Lead](../../profiles/qa_lead.md) owns accessibility, visual, interaction, and contract verification.
