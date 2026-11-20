---
tags: [ads/agent, ads/agent/orchestrator, ads/runtime/ovh]
color: purple
cssclasses: [ads-note, ads-purple]
status: CONFIRMED
---

# Global Orchestrator Agent

## Mission
Coordinate the tenant-scoped decision graph without calculating forecasts or bypassing approval.

## Responsibilities
- Establish authenticated tenant, store, SKU/category, horizon, and trace context.
- Route evidence through [[Evidence Intake Agent]] and [[Market Intelligence Agent]].
- Invoke [[Hybrid Forecast & XAI Agent]] only after contract validation.
- Route explicit `COLD_START`, `STALE`, `CONFLICTING_EVIDENCE`, and `INSUFFICIENT_EVIDENCE` states.
- Send verified artifacts to explanation, alert, and cart stages.
- Preserve retries, timeouts, provenance, versions, and audit events.

## Uses
[[Store Agent Context Builder]], [[Contract & Provenance Validation]], [[Provenance Audit & Observability]], [[Cold-Start & Evidence Routing]], [[Alert Qualification & Lifecycle]]

## Authority boundary
May coordinate and prepare decisions. It cannot create quantitative values, approve a cart, or submit a purchase order.

## Starts when
The orchestrator is the entry point for every ADS workflow.

- A manager requests a forecast, explanation, dashboard view, or cart review.
- A scheduled store evaluation or alert check begins.
- An approved system event requires a store-level decision.

**Example:** A manager opens Barsha's replenishment dashboard, so the orchestrator identifies Barsha and creates a traceable run.

## Receives
Only verified request and identity context.

- Authenticated tenant, store, user, and role.
- Product/category scope, time horizon, request type, and correlation ID.
- Subscription and permission information.

## Main action
It selects the correct store agent and controls the workflow order.

- Builds context through [[Store Agent Context Builder]].
- Affiliates the request with the correct [[Store Decision Agent Template]] instance.
- Calls evidence, market, peer, forecast, explanation, alert, and cart nodes when relevant.
- Routes missing, stale, cold-start, or failed states safely.

## Returns
One complete workflow response.

- Forecast/evidence state, explanation, alerts, cart status, warnings, and trace ID.
- Clear partial-failure or insufficient-evidence status when the full result is unavailable.

## Next node
The selected store agent becomes the store-level coordinator.

- Normal path: [[Store Decision Agent Template]].
- From there: evidence, market, cross-store, forecast, explanation, alert, and cart nodes.

## Does not
- It does not calculate forecasts or XAI values.
- It does not choose quantities through an LLM.
- It does not mix store contexts or bypass tenant isolation.
- It does not approve or submit purchase orders.
