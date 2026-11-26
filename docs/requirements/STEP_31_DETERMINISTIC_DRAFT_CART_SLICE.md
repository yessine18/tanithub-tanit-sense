# Step 31 - Deterministic Draft-Cart Slice

> **Status:** `[COMPLETED - PENDING OWNER ACCEPTANCE]`
> **Date:** 2026-11-26
> **Scope:** Constraint-checked draft replenishment cart without LLM or purchasing authority

## Purpose

Extend the authenticated workflow from forecast and XAI into a reusable deterministic
replenishment decision and one-line draft cart while preserving strict manager control.

## Decision flow

`forecast + XAI + operational snapshot + supplier snapshot + store constraints`

→ calculate demand velocity and uncertainty
→ calculate safety stock, reorder point, and effective inventory
→ enforce MOQ and carton-pack multiple
→ check supplier availability and freshness
→ check budget, storage capacity, and accepted delivery day
→ prepare a draft cart or return exact blockers
→ stop before review, approval, idempotency, or PO submission

## Output contract

Completed workflow results can now include a `cart_preparation` object containing:

- deterministic replenishment decision;
- individual constraint checks with `PASS`, `WARNING`, or `BLOCKED` state;
- explicit blocker codes;
- optional `DRAFT` cart proposal;
- original recommended quantity and untouched pending line state;
- forecast confidence and evidence references;
- constraint warnings requiring manager review;
- `purchasing_authorized: false`.

Older stored completed results without `cart_preparation` remain readable.

## Constraint policy

Hard blockers:

- non-actionable forecast state;
- no replenishment need;
- confidence below the configured minimum;
- MOQ or carton-pack violation;
- insufficient supplier availability;
- missing-current or stale supplier snapshot;
- budget or storage-capacity breach;
- expected delivery weekday outside configured accepted days.

Visible warnings that do not invent a constraint:

- remaining monthly budget not configured;
- storage capacity not configured;
- accepted delivery days not configured;
- supplier snapshot date unavailable for legacy candidate contracts.

Warnings remain attached to the draft line and must be revalidated before any later approval.

## POC behavior

- The packaged synthetic stock was adjusted from 18 to 12 on-hand units so the POC exercises a
  real proposal instead of landing exactly at the reorder point.
- The deterministic proposal is 12 units: two cartons of six and the supplier MOQ of 12.
- Synthetic landed procurement cost is 302.82 TND, including the existing 3% G. Flux fee.
- The POC supplier has 240 units available and a current-day synthetic snapshot.
- Missing budget, storage, and delivery preferences remain explicit warnings.

## Security and authority boundaries

- Clients still submit only workflow scope, never inventory, supplier, forecast, or price values.
- Tenant/store scope comes from the authenticated context.
- No LLM calculates or changes quantities, costs, constraints, or eligibility.
- The cart is `DRAFT`; every line remains `PENDING` with no approved quantity.
- No manager-approval endpoint, idempotency key, B2B client, or purchase order is invoked.
- Existing PostgreSQL and local immutable workflow-result boundaries are unchanged.

## Validation

- Cart math, MOQ, pack, landed cost, pending state, and evidence references are tested.
- Supplier availability/freshness, budget, storage, delivery, and confidence blockers are tested.
- Missing optional constraints are tested as visible warnings.
- Stock-sufficient results are tested to produce no cart.
- Authenticated POC execution and immutable result retrieval include the same draft proposal.

## Limitations and alerts

- All POC inventory, supplier, price, forecast, and market values remain synthetic.
- The disposable frontend does not yet render this backend draft cart.
- The proposal is not approval-ready when required manager constraints are missing.
- Prices, stock, budget, delivery, and availability must be freshly revalidated in a later approval
  step.
- Never connect this draft result directly to PO submission.

## Acceptance criteria

- The POC produces a deterministic 12-unit draft proposal with exact constraint evidence.
- Any hard constraint failure prevents proposal creation and returns a named blocker.
- Missing optional manager settings remain visible and are never silently assumed.
- Cart state remains `DRAFT`, line decision remains `PENDING`, and purchasing remains unauthorized.
- No direct ERP/POS, real BI result, LLM quantity, or external purchasing side effect is introduced.

