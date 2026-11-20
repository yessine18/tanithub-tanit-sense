---
tags: [ads/tool, ads/domain/approval, ads/agent/cart-approval]
cssclasses: [ads-note, ads-green]
status: CONFIRMED
---

# Authenticated Approval & Draft PO

## Purpose
Enforce the final human gate and stage an idempotent draft purchase order only after explicit authorization.

## Required checks
Authenticated actor, tenant role, cart state, fresh price and availability, MOQ/pack/budget/delivery validation, cryptographic idempotency key, atomic durable lock, and immutable audit event.

## Output
Audited rejection/override or a single idempotent draft-PO handoff to TanitHub.

## Rule
No autonomous purchase order. An in-memory lock cannot authorize production purchasing.

## Used by
[[AI Cart & Approval Agent]]

## Starts when
An authenticated manager explicitly approves the final cart.

**Example:** A `TENANT_PURCHASER` confirms Barsha's reviewed cart after all edits.

## Receives
- Authenticated actor/role, tenant, cart state, approved lines, fresh terms, approval token/signature, and idempotency key.

## Main action
- Revalidates price, availability, budget, MOQ, pack, delivery, and permissions.
- Acquires a durable atomic lock and stages one draft-PO handoff.

## Returns
- Audited idempotent draft-PO status.
- Or no PO plus a clear authorization, validation, concurrency, or integration error.

## Next node
TanitHub draft purchasing integration and audit/feedback capture.

## Does not
- No explicit approval means no PO.
- It does not use memory-only locking for production purchasing.
