---
tags: [ads/tool, ads/domain/audit, ads/agent/orchestrator, ads/agent/evidence-intake, ads/agent/market-intelligence, ads/agent/hybrid-forecast-xai, ads/agent/explanation-analytics, ads/agent/alert-automation, ads/agent/cart-approval]
cssclasses: [ads-note, ads-gray]
status: CONFIRMED
---

# Provenance Audit & Observability

## Purpose
Record every input, transformation, model/rule version, explanation, alert transition, cart edit, approval, failure, and fallback.

## Output
Tenant-scoped traces, immutable decision history, freshness and drift metrics, alert usefulness metrics, and operator diagnostics.

## Boundaries
PostgreSQL RLS protects business artifacts. Infrastructure monitoring and business-alert state remain distinct but correlated by trace identifiers.

## Used by
All ADS agents.

## Starts when
Any agent reads evidence, runs a model/rule, generates text, changes state, or encounters an error.

**Example:** One trace links the BI input, hybrid result, explanation, alert, manager edit, and final approval.

## Receives
- Tenant, actor, timestamps, sources, versions, trace ID, state transitions, fallback reason, and decision hash.

## Main action
- Writes searchable operational traces and immutable decision/audit events.
- Connects related steps without exposing unauthorized payloads.

## Returns
Evidence for debugging, security review, model/alert evaluation, and manager dispute resolution.

## Next node
Monitoring dashboards, audit review, evaluation, or incident investigation.

## Does not
- It does not become a cross-tenant data channel.
- It does not store secrets or unrestricted sensitive payloads in logs.
