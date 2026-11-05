# ADR-0007: Strict Human-in-the-Loop (HITL) Approval Gate for Restocking

## Status
**ACCEPTED** [CONFIRMED INVARIANT] (INV-02)

## Context
Automated inventory ordering without human verification risks committing merchant working capital inappropriately, especially under erratic seasonal transitions, supplier quality disputes, or local cash-flow constraints.

## Decision
Tanit-Sense acts strictly as a **decision-support and recommendation copilot**. **ZERO automated B2B purchase orders** are submitted to `b2b.tanithub.com` without explicit, authenticated validation from an authorized store purchasing manager (`TENANT_PURCHASER` or `TENANT_ADMIN`). Recommendations are delivered as explainable restock cards across the Merchant Dashboard, WhatsApp, Telegram, or Slack.

## Consequences
### Positive
- Total merchant agency and commercial trust: store owners retain full financial control.
- Captures critical operational feedback (rejection reason codes) to calibrate future models.
- Legal and contractual compliance: no unauthorized financial commitments.
### Negative / Trade-offs
- Procurement speed is bounded by the store manager's review response time. (Mitigated: 1-click approvals via WhatsApp/Telegram reduce latency to seconds).
