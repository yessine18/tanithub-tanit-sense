# Step 21 - Deterministic Orchestration Entry

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Authenticated workflow preflight and lifecycle routing; no downstream execution

## Purpose

Connect the tenant-scoped store-agent context to a typed, traceable orchestration entry point that
can later feed evidence intake and the existing deterministic forecast graph. This step deliberately
stops before reading BI results, executing models, invoking an LLM, preparing a cart, or purchasing.

## Implemented flow

`authenticated store-agent context`

→ validate request type and store/SKU/category target shape

→ generate workflow-run and trace identifiers

→ inspect the system-owned store lifecycle

→ return the explicit next routing node and limitations

The contract is available at `POST /api/v1/store-agent/workflow-entry`.

## Supported request scopes

- Request types: dashboard, forecast, explanation, alert check, and cart review.
- Targets: entire store, one SKU, or one category.
- Store targets cannot include a target identifier.
- SKU and category targets require a bounded target identifier.
- Optional forecast horizon is limited to 1–365 days.
- Tenant, store, actor, role, and subscription are never accepted from the request body.

## Lifecycle routing

| Store lifecycle | Entry status | Next logical node |
|---|---|---|
| `ACTIVE` | `READY_FOR_EVIDENCE` | `EVIDENCE_INTAKE` |
| `COLD_START` | `COLD_START_EVIDENCE_REQUIRED` | `COLD_START_EVIDENCE_ROUTING` |
| `PRE_OPENING` | `PRE_OPENING_EVIDENCE_REQUIRED` | `PRE_OPENING_EVIDENCE_ROUTING` |
| `INACTIVE` | `BLOCKED_INACTIVE_STORE` | `END` |

These are routing decisions, not claims that sufficient evidence or a usable forecast exists.

## Explicit non-actions

Every response declares:

- `execution_started = false`
- `quantitative_output_produced = false`
- `llm_invoked = false`
- `purchasing_authorized = false`

## Validation

- Each lifecycle state routes deterministically.
- Cold-start and pre-opening limitations remain visible.
- Inactive stores stop before evidence intake.
- Invalid target shapes are rejected.
- Attempts to inject tenant or role fields are rejected.
- Workflow and trace identifiers are created without fabricating downstream results.

## Limitations and alerts

- Workflow runs and traces are returned but not durably persisted yet.
- Evidence intake is only named as the next boundary; Step 21 does not execute it.
- The existing restock graph still requires a governed `StoreCandidateContext`.
- Cart-review entry does not authorize or revalidate a cart.
- No frontend change was made.

## Acceptance criteria

- Future TanitHub clients can request a safe workflow preflight through a stable backend contract.
- Store lifecycle controls routing before quantitative or generative execution.
- The response cannot be mistaken for a forecast, recommendation, approval, or purchase.
- The next implementation can add governed evidence assembly behind this boundary.
