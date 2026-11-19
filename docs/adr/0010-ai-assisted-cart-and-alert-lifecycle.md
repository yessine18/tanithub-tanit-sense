# ADR-0010 — AI-Assisted Replenishment Cart and Alert Lifecycle

## Status

**ACCEPTED** `[CONFIRMED]` on 2026-11-19

## Context

Recommendations must be easy to act on without removing manager authority. Unstructured notifications create fatigue, while an opaque pre-filled cart can lead to accidental purchasing or misunderstood constraints.

## Decision

1. Tanit-Sense may prepare a tenant-scoped cart containing recommended lines, quantities, confidence, reasons, constraints, cost, delivery implications, and forecast coverage.
2. Managers can accept, edit, remove, reject, snooze, or override lines before explicit final approval.
3. Quantity editing continuously validates MOQ, pack multiples, supplier availability, budget, delivery windows, and price changes.
4. Overrides collect structured reason codes and optional comments for audit and model feedback.
5. Alerts use a lifecycle of detected, qualified, prioritized, grouped, delivered, acknowledged, snoozed, resolved, or expired.
6. Alert identity and deduplication keys include tenant, store, SKU or category, alert type, evidence window, and rule or model version.
7. Severity combines business impact, urgency, confidence, novelty, and actionability. Low-confidence or non-actionable signals stay in analytics instead of interrupting the manager.
8. Final purchase submission remains protected by authentication, authorization, revalidation, durable idempotency, and audit logging.

## Consequences

### Positive

- Managers receive an efficient review workflow with visible control.
- Alert fatigue is reduced through grouping, deduplication, snoozing, and resolution tracking.
- Overrides provide valuable feedback to BI and platform models.

### Trade-offs

- Cart state and alert state require durable storage and concurrency rules.
- UI acceptance testing must cover constraint changes, stale prices, partial failures, and repeated actions.
- Notification channels must preserve tenant isolation and signed action integrity.
