# Step 17 - Persistent Store-Profile Onboarding

> **Status:** `[COMPLETED - AWAITING OWNER ACCEPTANCE]`
> **Date:** 2026-11-24
> **Scope:** Authenticated profile persistence; no identity-provider or live BI integration

## Purpose

Move the store characteristics, manager preferences, and operational constraints collected by the
POC toward a durable, tenant-safe backend contract. This step persists the profile behind an
authenticated API but does not connect the simulated browser form to it yet.

## Implemented flow

`verified tenant-admin token`

→ validate editable characteristics, preferences, and constraints

→ derive tenant and v1 store identity from the verified token

→ label a newly onboarded store `COLD_START`

→ create or update the tenant-scoped profile inside an RLS transaction

→ append a tamper-evident audit event in the same transaction

→ allow authorized tenant users to read the stored profile

## API and permissions

- `PUT /api/v1/store/profile`: `TENANT_ADMIN` on Premium or Premium TanitHub.
- `GET /api/v1/store/profile`: `TENANT_VIEWER`, `TENANT_PURCHASER`, or `TENANT_ADMIN` on an eligible
  subscription.
- `PLATFORM_ADMIN`, distributor roles, Starter users, and unauthenticated callers cannot access the
  tenant profile.
- Client-supplied `tenant_id`, `store_id`, lifecycle, source system, or audit identity is rejected.

## Stored profile sections

- Store name, country, region, catchment area, format, and primary category.
- Manager risk posture, objective, delivery cadence, alert preference, and local context.
- Budget cap, storage capacity, accepted delivery days, and logistics mode.
- System-owned lifecycle state, source system, version, and timestamps.

Preferences remain constraints and personalization context. They are not stored or presented as
observed demand evidence.

## Data and migration

- Migration `0005_store_profiles` extends the existing RLS-protected `store_profiles` table.
- Existing rows receive explicit legacy migration provenance and cold-start status.
- The repository keeps the existing system-owned lifecycle when a manager later edits preferences.
- The downgrade removes the added fields and therefore requires a database backup first.

## Validation

- Admin create/update and viewer read behavior.
- Starter, platform-admin, and unauthorized write rejection.
- Client identity-spoofing rejection.
- Repository cross-tenant rejection and same-transaction audit creation.
- Lifecycle preservation on later manager edits.
- Full RLS metadata, migration, lint, typing, security, and regression checks.

## Open decisions and alerts

- `[OPEN]` Identity provider, account verification, invitations, and tenant creation workflow.
- `[OPEN]` Whether a future organization tenant may own multiple stores; v1 currently maps one
  authenticated tenant to one store profile.
- `[OPEN]` Who may transition lifecycle from `PRE_OPENING` or `COLD_START` to `ACTIVE`.
- `[OPEN]` Final allowed values for formats, categories, objectives, logistics modes, and budgets.
- Do not call this account registration: it is authenticated profile onboarding after identity and
  tenant provisioning.
- Do not connect the POC form until authentication and error/retry UX are approved.

## Acceptance criteria

- A tenant administrator can persist a complete, validated profile.
- Authorized tenant users can read only the profile visible through their RLS context.
- Identity, provenance, audit actor, and initial cold-start state are server-controlled.
- Preferences and constraints remain separate from demand evidence.
- No live BI, ERP/POS, account-provider, or purchasing integration is introduced.
