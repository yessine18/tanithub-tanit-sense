---
tags: [ads/tool, ads/domain/data, ads/agent/evidence-intake, ads/agent/cart-approval]
cssclasses: [ads-note, ads-blue]
status: CONFIRMED
---

# Manager Feedback Capture

## Purpose
Record accepted, edited, rejected, snoozed, and overridden recommendations as governed learning evidence.

## Contract
Authenticated actor, tenant, store, recommendation, original value, final value, reason code, optional comment, timestamp, and audit hash.

## Output
Immutable decision event for evaluation by BI and platform models; feedback is not automatically treated as demand truth.

## Used by
[[AI Cart & Approval Agent]], [[Evidence Intake Agent]]

## Starts when
A manager accepts, edits, rejects, snoozes, or overrides a recommendation.

**Example:** The manager reduces 24 units to 18 and selects `CASH_FLOW_TIGHT`.

## Receives
- Authenticated actor, tenant, store, recommendation, original value, final value, reason code, comment, and timestamp.

## Main action
- Links the decision to the original recommendation.
- Creates an immutable audit hash and structured feedback event.

## Returns
Feedback record for product evaluation, alert-quality analysis, and future model assessment.

## Next node
[[Evidence Intake Agent]], evaluation pipelines, and [[Provenance Audit & Observability]].

## Does not
- It does not overwrite the original recommendation.
- It does not treat one manager decision as proof of real demand.
