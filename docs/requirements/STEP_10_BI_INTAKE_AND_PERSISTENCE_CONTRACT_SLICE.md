# Step 10 - BI Intake and Persistence Contract Slice

> **Status:** `[IMPLEMENTED]` pending owner feedback  
> **Date:** 2026-11-23  
> **Scope:** Transport-neutral BI-result validation and tenant-safe persistence ports

## Purpose

Prepare a stable boundary for future BI results without choosing or connecting a live transport,
database workflow, BI vendor, ERP/POS source, or production schedule.

## Implemented contract flow

`future transport adapter (file, API, or approved connector)`

→ provide raw batch bytes and row mappings

→ calculate SHA-256 batch identity

→ skip duplicate batches received within 24 hours unless `reprocess=true`

→ validate each BI result independently

→ accept fresh or visibly stale results

→ quarantine invalid schema, cross-tenant, future-cutoff, and duplicate-business-key records

→ persist accepted records through a tenant-explicit repository port

## Quality behavior

- One invalid store/SKU record does not block unrelated valid records.
- Quarantine entries expose row number, stable error code, safe message, and raw-record
fingerprint without copying the full source row.
- Stale results remain accepted with `STALE` quality so XAI and alerts can expose them; they are
not silently treated as fresh.
- Future data cutoffs and tenant mismatches are blocked.
- Record identity retains tenant, store, grain, SKU/category, horizon, generation time, and model
version.

## Adapter boundaries

- `BatchWatermarkStore` owns future durable batch deduplication.
- `BIForecastResultRepository` owns tenant-scoped persistence and latest-result queries.
- In-memory implementations exist only for contract tests.
- `[TO VALIDATE]` BI delivery transport, schedule, schema mapping, feature disclosure, confidence
meaning, retention, and ownership SLA.
- `[OPEN]` Production PostgreSQL adapter, atomic transaction boundary, quarantine persistence,
and operations runbook.

## Architecture decision

No new ADR is required for this step. The slice implements accepted ADR-0008 and does not select
a difficult-to-reverse production transport or persistence mechanism. A new ADR is required if a
future meeting selects a mandatory delivery protocol or changes the database boundary.

## Validation

- Tests cover partial batch success, invalid schema, tenant mismatch, future cutoff, visible stale
status, duplicate records, 24-hour duplicate batches, explicit replay, and tenant isolation.
- The repository rejects cross-tenant writes and cannot return one tenant's result to another.
- No protected `data/` file is read, moved, or modified.

## Acceptance criteria

- Intake is transport-neutral and contract-versioned.
- Every accepted result preserves provenance and model identity.
- Every rejected result has a stable quarantine reason.
- Persistence calls require an explicit tenant ID.
- No live system or production database is connected.
