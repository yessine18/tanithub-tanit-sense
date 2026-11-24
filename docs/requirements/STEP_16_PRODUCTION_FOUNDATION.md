# Step 16 - Production Foundation

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-24
> **Date:** 2026-11-24
> **Scope:** Durable BI-intake evidence, tenant isolation, readiness, and fail-closed controls

## Purpose

Replace the remaining in-memory-only production boundaries with a small, testable foundation.
This step does not connect to the BI department, deploy production infrastructure, submit purchase
orders, or replace the simulated POC experience.

## Implemented foundation

- Added tenant-scoped PostgreSQL records for BI intake batches and quarantined rows.
- Extended accepted BI results with batch provenance, grain, source, confidence definition,
  calibration, unit, freshness state, and a tenant-unique business key.
- Added an async PostgreSQL repository that stores a validated outcome atomically and rejects
  cross-tenant accepted records.
- Added a reversible Alembic migration. Older BI rows are retained as explicitly stale legacy
  evidence; missing provenance is never invented.
- Added and forced fail-closed PostgreSQL RLS on both new tenant tables.
- Replaced the placeholder readiness response with active PostgreSQL and Redis checks. Readiness
  returns HTTP 503 when either required dependency is unavailable.
- Disabled the in-memory idempotency fallback in staging and production.
- Restricted store purchasing so a platform administrator cannot spend for a tenant.
- Replaced credentialed wildcard CORS with an explicit origin allowlist.

## Governed boundaries

- Tenant identity still comes only from verified JWT claims and transaction-local RLS context.
- No direct ERP/POS dependency was added.
- Raw quarantined BI payloads are not stored; only error metadata and a SHA-256 fingerprint are
  retained.
- Deterministic code owns validation, deduplication, persistence, and readiness decisions.
- No LLM participates in quantities, permissions, database writes, or health decisions.

## Validation

- Focused unit and integration tests cover atomic staging, cross-tenant rejection, readiness success
  and failure, production Redis selection, and RLS metadata.
- Alembic offline SQL generation validates the complete migration chain.
- The live PostgreSQL RLS penetration test remains available for CI and skips locally when
  PostgreSQL is absent.

## Rollback

- Migration `0004_bi_intake` has a downgrade path.
- A backup is required before downgrade because batch and quarantine evidence would be removed.
- Downgrade fails safely when category-grain BI rows exist because the older schema cannot represent
  them.
- Application rollback must use a schema-compatible release and re-run readiness plus tenant
  isolation checks.

## Open decisions and alerts

- `[OPEN]` BI transport, authentication, delivery schedule, and production ownership.
- `[OPEN]` Retention periods for batch, quarantine, and accepted-result evidence.
- `[OPEN]` Production CORS origins and secret values.
- `[TO VALIDATE]` Backup restoration, live migration upgrade/downgrade, and RLS penetration on the
  target PostgreSQL environment.
- Do not expose a BI intake endpoint until authentication, authorization, rate limits, and the
  transport contract are approved.
- Do not treat active dependency readiness as proof that business evidence is fresh or sufficient.

## Acceptance criteria

- BI intake evidence is durable, tenant-scoped, provenance-preserving, and RLS-protected.
- Cross-tenant accepted records are rejected before persistence.
- Production purchasing cannot fall back to an in-memory idempotency lock.
- Readiness fails closed when PostgreSQL or Redis is unavailable.
- No real BI, ERP, PO, or deployment integration is introduced.
