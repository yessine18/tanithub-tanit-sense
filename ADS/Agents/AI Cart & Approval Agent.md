---
tags: [ads/agent, ads/agent/cart-approval, ads/runtime/ovh]
color: green
cssclasses: [ads-note, ads-green]
status: CONFIRMED
---

# AI Cart & Approval Agent

## Mission
Prepare an explainable, constraint-aware replenishment proposal and protect the authenticated human decision gate.

## Responsibilities
- Show proposed quantity, coverage, confidence, drivers, MOQ, pack, availability, delivery, price, landed cost, and warnings.
- Support accept, edit, remove, reject, snooze, and override actions.
- Recalculate and revalidate every changed or stale line.
- Capture structured override reasons while preserving the original recommendation.
- Verify tenant role and explicit final approval before an idempotent draft PO is staged.

## Uses
[[Operational Constraint Solver]], [[AI Cart Preparation]], [[Authenticated Approval & Draft PO]], [[Manager Feedback Capture]], [[Provenance Audit & Observability]]

## Boundary
A pre-filled cart is a proposal. No purchase action is allowed without authenticated manager approval, durable idempotency, and audit logging.

## Starts when
An actionable recommendation needs manager review.

- An alert proposes replenishment.
- The manager opens, edits, rejects, snoozes, or approves a cart.
- A price, supplier, or delivery value changes before submission.

**Example:** Barsha receives three proposed cart lines and the manager reduces one quantity.

## Receives
- Proposed products and quantities.
- Forecast coverage, confidence, drivers, and limitations.
- MOQ, packs, budget, supplier availability, price, cost, and delivery information.
- Authenticated manager role and current cart state.

## Main action
- Builds the explainable cart and preserves original recommendations.
- Recalculates every manager edit and shows constraint effects immediately.
- Records rejection/override reasons and verifies final approval permissions.
- Revalidates fresh terms before staging a draft PO.

## Returns
- Updated proposal, accepted/rejected/snoozed/overridden state, and audit events.
- One idempotent draft-PO handoff only after explicit approval.

## Next node
- TanitHub draft purchasing integration after approval and revalidation.
- [[Manager Feedback Capture]] for every manager decision.

## Does not
- It does not silently change quantities or hide constraints.
- It does not treat a pre-filled cart as approval.
- It does not submit an order automatically or without durable idempotency.
