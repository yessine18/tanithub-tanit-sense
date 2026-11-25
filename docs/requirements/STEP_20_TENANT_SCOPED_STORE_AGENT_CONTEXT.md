# Step 20 - Tenant-Scoped Store-Agent Context

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Reusable backend context and read-only API; no new frontend or live AI integration

## Purpose

Implement the backend boundary behind the ADS store-agent template so any future TanitHub frontend
can request the correct store context without copying agent code, creating permanent LLM memory, or
trusting browser-supplied tenant identifiers.

## Implemented flow

`verified JWT tenant and role`

→ tenant-scoped store-profile repository

→ deterministic identity/profile boundary validation

→ stable logical store-agent instance identifier

→ request-scoped store profile, preferences, constraints, lifecycle, and provenance

→ explicit profile-driven routing state

The read-only contract is available at `GET /api/v1/store-agent/context`.

## Contract behavior

- The agent instance identifier is stable for the same tenant, store, and template version.
- Different users of the same store load the same logical agent instance with their own verified
  actor context.
- Lifecycle maps explicitly to active, cold-start, pre-opening, or inactive profile routing.
- Manager preferences remain labeled as constraints and never as demand evidence.
- Profile source and update time are carried into the context for provenance.
- The context is reconstructed per request and is not uncontrolled conversational memory.

## Security boundaries

- Tenant, actor, role, and subscription come only from the verified token.
- The repository remains RLS-scoped outside local demo mode.
- A mismatched tenant or store fails closed.
- Starter subscriptions and unauthorized roles remain blocked by the existing profile-read policy.
- The browser cannot request another tenant by passing an identifier.
- Cross-store context is `DISABLED_PENDING_APPROVAL`.

## Cross-store status

The Cross-Store Intelligence Agent exists in ADS, but Step 20 does not activate it. Implementation
still requires approved minimum cohort size, comparison dimensions, aggregation ownership,
de-identification policy, and tenant opt-in/opt-out behavior. A store-scoped request must never query
another tenant's raw records.

## Validation

- Stable agent identity is independent of the current manager.
- Cold-start state remains explicit.
- Preferences cannot be represented as demand evidence.
- Missing profiles return `404`.
- Foreign tenant/store profiles return `403`.
- Starter subscriptions remain rejected.

## Limitations and alerts

- This step loads context only; it does not execute forecasting, LLM reasoning, alerts, or carts.
- It does not persist agent memory or workflow runs.
- Multi-store organizations remain undefined under the v1 one-store-per-tenant boundary.
- Do not enable raw cross-tenant lookup from this endpoint.

## Acceptance criteria

- A future frontend can consume the typed store-agent context without depending on the current POC.
- The logical agent instance is stable, tenant-scoped, and template-versioned.
- Context routing is deterministic and honest about cold-start state.
- Cross-store intelligence remains closed until separately governed.
