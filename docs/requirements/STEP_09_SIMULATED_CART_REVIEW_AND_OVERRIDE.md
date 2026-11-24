# Step 9 - Simulated Cart Review and Override

> **Status:** `[IMPLEMENTED]` pending owner feedback  
> **Date:** 2026-11-23  
> **Scope:** Constraint-aware browser-session cart review and deterministic review contracts

## Purpose

Let a store manager challenge every proposed line while preserving the original recommendation,
constraint evidence, XAI context, and review history. This step simulates approval only and never
submits an order.

## Implemented review flow

`XAI-backed cart proposal`

→ inspect demand, confidence, stock assumption, MOQ, pack, availability, delivery, and cost

→ accept the unchanged line, edit and override it, reject it, or remove it

→ require a structured reason for every override, rejection, or removal

→ recalculate quantities and totals deterministically

→ preserve the original quantity and append a manager review event

→ require every line to be resolved and at least one active line to remain

→ show a final simulation summary with an explicit no-order boundary

## Structured reasons

- `LOCAL_STORE_KNOWLEDGE`
- `CASH_FLOW_TIGHT`
- `OVERSTOCK_RISK`
- `MANUAL_RESTOCK_ALREADY_PLACED`
- `SUPPLIER_OR_DELIVERY_CONSTRAINT`
- `OTHER`

## Constraints and boundaries

- Quantity edits remain MOQ- and pack-multiple constrained.
- A changed quantity cannot be accepted as the original proposal; it must be recorded as an
override.
- Rejected and removed lines approve zero units but preserve their original recommendation.
- Every review action is recorded in browser-session audit history.
- The POC does not authenticate a production purchaser, create an idempotency key, call a B2B
client, or submit a purchase order.
- Production approval must revalidate price, availability, budget, delivery, authorization, and
staleness atomically.

## Validation

- Tests cover accepted, overridden, rejected, invalid-pack, missing-reason, pending-line, and
empty-active-cart cases.
- Contract tests confirm the original quantity and append-only review event are preserved.
- Dashboard tests confirm structured reasons, review counts, audit history, and the no-order
boundary.

## Acceptance criteria

- Every line exposes evidence and operational constraints before action.
- Original and final quantities remain distinguishable.
- Overrides, rejections, and removals cannot proceed without a reason.
- Final simulation approval cannot proceed while lines are pending.
- No POC action creates a financial or external-system side effect.
