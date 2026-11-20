---
tags: [ads/tool, ads/domain/cart, ads/agent/alert-automation, ads/agent/cart-approval]
cssclasses: [ads-note, ads-green]
status: CONFIRMED
---

# AI Cart Preparation

## Purpose
Create a tenant-scoped, explainable replenishment proposal without purchasing authority.

## Line content
Product, proposed quantity, forecast coverage, confidence, drivers, MOQ, pack, availability, delivery, price, landed cost, warnings, provenance, and limitations.

## States
Draft, pending review, edited, rejected, snoozed, overridden, pending approval, approved, submission failed, and submitted.

## Used by
[[Alert Automation Agent]], [[AI Cart & Approval Agent]]

## Starts when
One or more recommendations are useful and actionable for a manager.

**Example:** Three high-priority replenishment recommendations are grouped into one review cart.

## Receives
- Products, feasible quantities, confidence, reasons, coverage, constraints, prices, costs, delivery, and warnings.

## Main action
- Creates tenant-scoped cart lines and preserves the original recommendation.
- Exposes accept, edit, remove, reject, snooze, and override actions.

## Returns
A draft/pending-review cart with complete evidence and state.

## Next node
[[AI Cart & Approval Agent]] and [[Authenticated Approval & Draft PO]].

## Does not
- It does not create a financial commitment.
- It does not mark a pre-filled cart as approved.
