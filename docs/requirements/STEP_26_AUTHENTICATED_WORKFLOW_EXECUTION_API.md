# Step 26 - Authenticated Workflow Execution API

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Secure execution boundary and coordinator; production input adapters remain unavailable

## Purpose

Expose the reusable deterministic workflow through an authenticated, rate-limited API without
allowing browsers to submit tenant identity, evidence, forecasts, inventory, supplier terms, roles,
or model outputs.

## Public contract

`POST /api/v1/workflow-executions`

The request accepts only the strict workflow scope:

- request type;
- store, SKU, or category target;
- bounded target identifier where required;
- optional 1–365 day horizon;
- contract version.

Unknown fields—including tenant IDs, store IDs, roles, subscriptions, evidence, and quantities—are
rejected.

## Authenticated execution flow

`verified tenant user`

→ load matching store-agent context

→ enforce tenant/user rate limit

→ build workflow entry

→ fetch evidence and numerical inputs from trusted server-side provider ports

→ assemble and validate candidate readiness

→ run deterministic forecast/XAI graph

→ persist immutable result

→ return no-store response

## Server-side provider boundary

The `WorkflowInputProvider` is the only source for BI results, platform signals, market evidence,
inventory snapshots, supplier constraints, and deterministic platform-model outputs. None of these
are accepted from the public request.

The default provider is intentionally unavailable until real governed adapters are configured.
Therefore the endpoint currently returns `503` instead of fabricating inputs or trusting POC data.

## Rate limiting

- Keyed by verified tenant and user identifiers.
- Atomic Redis fixed-window enforcement in production and staging.
- Redis failure returns `503`; production never falls back to process memory.
- Local development uses a coroutine-safe in-memory limiter.
- Current default is 10 requests per 60 seconds and is `[TO VALIDATE]` before production.
- `429` responses include `Retry-After` and rate-limit headers.

## Security behavior

- Missing authentication returns `401`.
- Starter subscriptions and non-tenant roles remain blocked by existing policy.
- Store-agent context must exactly match authenticated user, tenant, role, and subscription.
- Cross-tenant evidence is rejected again by downstream boundaries.
- Successful responses use private no-store cache headers.
- No LLM, alert, cart, approval, or purchasing action is invoked.

## Validation

- The coordinator executes the full server-side deterministic sequence and persists the result.
- Raw identity/evidence field injection is rejected.
- Rate-limit rejection stops before coordinator execution.
- Missing server-side adapters fail closed with `503`.
- Production selects Redis; local development alone selects memory.
- Unauthenticated requests fail.
- Existing authentication, persistence, forecasting, XAI, and RLS tests remain valid.

## Limitations and alerts

- The default endpoint cannot execute real workflows until trusted adapters are implemented.
- No live Redis or PostgreSQL integration test ran locally.
- Production rate, burst, timeout, concurrency, and request-idempotency policy remain `[OPEN]`.
- No asynchronous job queue or polling contract exists.
- This endpoint never authorizes a cart or purchase.

## Acceptance criteria

- Public clients can submit workflow intent only, never numerical evidence or identity scope.
- Authentication and rate limiting occur before deterministic execution.
- Production rate limiting fails closed without Redis.
- Unconfigured evidence adapters return an honest unavailable response.
- Successful internal execution persists and returns only a governed deterministic result.
