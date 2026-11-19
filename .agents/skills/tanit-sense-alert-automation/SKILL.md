---
name: tanit-sense-alert-automation
description: Design or review tenant-aware business alerts and automation for forecast risk, stock exposure, anomalies, external-market changes, and cart actions. Use for severity, lifecycle, deduplication, routing, snoozing, escalation, acknowledgment, or alert-fatigue controls. Excludes infrastructure incident response unless it affects a business-alert contract.
color: "#EC407A"
tags:
  - skill
  - role/alert-automation-engineer
  - domain/alerting
---

# Alert Automation

## Alert contract

Every alert requires a stable identifier, tenant, store scope, affected entity, type, severity, confidence, evidence window, source versions, first and last observed times, recommended action, lifecycle state, deduplication key, and audit history.

## Lifecycle

Use `DETECTED`, `QUALIFIED`, `DELIVERED`, `ACKNOWLEDGED`, `SNOOZED`, `RESOLVED`, and `EXPIRED`. Preserve transitions and actor identity. A snooze suppresses delivery without deleting the underlying condition.

## Prioritization

Rank alerts using deterministic business impact, urgency, confidence, novelty, and actionability. Keep weak or non-actionable signals in analytics. Reserve interruptive channels for conditions with a clear manager action and bounded response window.

## Noise control

- Deduplicate by tenant, store, SKU or category, alert type, evidence window, and rule or model version.
- Group related alerts into one manager task when they share a cause or cart action.
- Inhibit dependent alerts when a higher-level condition explains them.
- Apply cooldowns and escalation policies explicitly.
- Measure acknowledgment, action, override, recurrence, and false-positive rates.

Prometheus Alertmanager supplies useful grouping, routing, inhibition, and silence patterns. Business alerts still need tenant-aware application persistence and authorization. Read [the open-source foundation registry](../../references/open-source-foundations.md) before framework selection.

## Automation boundary

Automations may create alerts, tasks, explanations, or draft carts. They cannot approve purchasing, bypass tenant authorization, or convert low-confidence evidence into a numerical forecast.

## Validation

Test duplicate events, out-of-order events, retries, concurrent acknowledgments, stale evidence, channel failure, snoozing, escalation, resolution, and cross-tenant isolation.

## Handoffs

- [Hybrid Forecast and XAI Engineer](../../profiles/forecasting_ml_engineer.md) provides governed risk and anomaly events.
- [Product Analytics and UX Engineer](../../profiles/product_analytics_ux_engineer.md) owns in-product alert presentation.
- [Backend Engineer](../../profiles/backend_engineer.md) owns durable state and channel adapters.
- [Security Engineer](../../profiles/security_engineer.md) reviews signed actions and tenant boundaries.
