---
tags: [ads/tool, ads/domain/alerts, ads/agent/orchestrator, ads/agent/alert-automation]
cssclasses: [ads-note, ads-gray]
status: CONFIRMED
---

# Alert Qualification & Lifecycle

## Purpose
Prioritize, group, deduplicate, deliver, acknowledge, snooze, resolve, and expire business alerts.

## Deterministic policy
Severity combines business impact, urgency, confidence, novelty, and actionability. Weak or unactionable evidence stays in analytics.

## Identity
Tenant, store, SKU/category, type, evidence window, and rule/model version form the deduplication boundary.

## Used by
[[Global Orchestrator Agent]], [[Alert Automation Agent]]

## Starts when
A risk, anomaly, market change, or cart event could require attention.

**Example:** A high-impact stock exposure is detected twice within the same evidence window.

## Receives
- Tenant/store/entity, event type, impact, urgency, confidence, novelty, actionability, evidence window, and existing state.

## Main action
- Scores priority, deduplicates, groups, suppresses noise, and applies cooldown/snooze/escalation policy.

## Returns
Prioritized/grouped alert, analytics-only event, snoozed item, resolved state, or suppressed duplicate.

## Next node
Manager notification, dashboard, or [[AI Cart Preparation]].

## Does not
- It does not approve the recommended action.
- It does not repeatedly interrupt managers with the same low-value event.
