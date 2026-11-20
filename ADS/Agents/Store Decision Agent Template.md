---
tags: [ads/agent, ads/agent/store-decision, ads/runtime/ovh]
color: blue
cssclasses: [ads-note, ads-blue]
status: CONFIRMED
---

# Store Decision Agent Template

## Role
This is the reusable agent template behind every store. When a store signs up, TanitHub creates a tenant-scoped store profile and the orchestrator loads a logical agent instance with that store's approved context.

The system reuses one governed implementation. It does not copy source code or create an uncontrolled permanent LLM memory for every store.

## Starts when
The orchestrator identifies the store linked to the authenticated request.

- A manager opens the dashboard or asks a question.
- A scheduled forecast or alert check starts.
- A cart review or store-preference update occurs.

**Example:** The Barsha manager logs in, so the orchestrator loads the Barsha store agent context—not the Zen or franchise context.

## Receives
Only the context allowed for the selected store and tenant.

- Store identity, type, location, catchment, and operating pattern.
- Manager preferences, risk tolerance, objectives, and notification choices.
- Budget, MOQ, pack, supplier, delivery, and cart constraints.
- Current workflow request, role permissions, and approved evidence references.

**Example:** Barsha may prefer conservative quantities and weekly delivery; those settings personalize its agent without being treated as sales evidence.

## Main action
Acts as the store-level coordinator and context owner.

- Builds the store context through [[Store Agent Context Builder]].
- Requests validated evidence and relevant specialist analysis.
- Keeps all calculations and explanations tied to the correct store.
- Preserves the store's preferences across dashboard, alerts, and cart review.

**Example:** It asks for weather evidence only for the Barsha catchment and applies Barsha's MOQ and budget rules to the cart.

## Returns
A store-specific decision package.

- Forecast and evidence state.
- Store-specific explanation and dashboard context.
- Relevant alerts and proposed cart.
- Warnings, limitations, and audit trace.

**Example:** The result explains why Barsha's recommendation differs from a similar peer store while keeping the peer data protected.

## Next node
The next node depends on the request.

- [[Evidence Intake Agent]] for approved store evidence.
- [[Market Intelligence Agent]] for local and web signals.
- [[Cross-Store Intelligence Agent]] for peer patterns when allowed.
- [[Hybrid Forecast & XAI Agent]] for quantitative output.
- Explanation, alerts, and cart agents for manager delivery.

## Does not
The store agent is scoped and supervised.

- It cannot read another tenant's raw data.
- It cannot calculate numbers through an LLM.
- It cannot treat preferences as demand evidence.
- It cannot approve or submit a purchase order.
- It cannot keep ungoverned personal memory outside approved store-profile fields.
