# Step 19 - Simulated Authenticated POC Profile Connection

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Development-only simulated authentication and in-memory profile persistence

## Purpose

Connect the existing store-manager POC to the authenticated Step 17 store-profile contract without
selecting an identity provider, provisioning real tenants, or requiring a database.

## Implemented flow

`manager selects or creates a simulated store`

→ development-only demo session derives tenant and user identity server-side

→ short-lived tenant-admin token remains in page memory

→ POC submits the store profile through the real authenticated `/api/v1/store/profile` contract

→ profile is held in a tenant-scoped in-memory repository until the process restarts

The standalone Node.js POC cannot issue a session and visibly continues in browser-only mode.

## Security and architecture boundaries

- The demo-session route works only when `ENVIRONMENT=development` and `ENABLE_DEMO_AUTH=true`.
- The route is absent from generated OpenAPI documentation and returns `404` outside development.
- Browser input cannot choose tenant IDs, user IDs, roles, or subscription tiers.
- Tenant and user identifiers are deterministically derived on the server from the simulated store.
- Tokens expire within a configured 5-to-60-minute window and are never written to browser storage.
- Profile authorization still passes through the production API authentication and role checks.
- No identity provider, password, email verification, real tenant provisioning, database, or external
  integration was added.
- This adapter does not authorize purchases or prove production security.

## Validation

- A development demo session can save and read a tenant-scoped profile through the existing API.
- Attempts to inject tenant or role fields are rejected.
- Production mode cannot access the demo-session route.
- The demo endpoint is excluded from OpenAPI.
- Existing profile API and dashboard tests remain valid.

## Limitations and alerts

- In-memory profiles disappear when the API process restarts.
- The deterministic simulated identity is not a real authenticated person.
- Multi-store organization membership remains undefined.
- The standalone Node.js experience remains browser-only.
- Do not enable this adapter in staging or production.
- Do not use demo tokens for purchasing, deployment authorization, or security acceptance.

## Acceptance criteria

- The POC can demonstrate an authenticated profile-save journey without real infrastructure.
- Production and staging remain closed to the demo-session endpoint.
- Security-sensitive identity fields remain server-owned.
- Failure to reach the local API is visible and falls back without pretending persistence succeeded.
- All AI, forecast, cart, and purchase behavior remains simulated.
