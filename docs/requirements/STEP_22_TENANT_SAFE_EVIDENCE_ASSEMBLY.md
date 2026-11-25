# Step 22 - Tenant-Safe Evidence Assembly

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Internal evidence assembly contract; no live adapters or forecast execution

## Purpose

Create the governed boundary between workflow routing and deterministic candidate construction. The
assembler collects records already fetched by trusted adapters, revalidates their tenant/store/target
scope, evaluates external-evidence validity, and returns an honest evidence bundle.

## Implemented flow

`store-agent context + workflow entry + trusted evidence records`

→ confirm workflow and agent identity match

→ reject cross-tenant, cross-store, or wrong-target records

→ retain typed BI, platform, external-market, and supplier evidence

→ evaluate external validity, decay, and conflicts

→ return collected, limited, empty, or blocked assembly state

## Governed evidence families

- Approved BI forecast results.
- TanitHub platform signals.
- External market evidence with provenance and validity windows.
- Supplier pack, MOQ, price, availability, and lead-time constraints.
- Store profile, preferences, and operational constraints remain in the store-agent context.

## Safety behavior

- BI and platform records must exactly match the verified tenant and store.
- Tenant/store-specific external evidence must match; global evidence may remain unscoped.
- Supplier constraints must match the tenant and requested SKU where applicable.
- SKU/category workflow targets reject mismatched evidence.
- Inactive workflows remain blocked.
- Missing BI, platform, or optional external evidence is reported, never fabricated.
- Expired/future external evidence and conflicts remain visible as limitations.

## Assembly states

- `COLLECTED`: all supplied governed families pass without detected limitations.
- `COLLECTED_WITH_LIMITATIONS`: evidence exists but one or more families are missing, stale, or
  conflicting.
- `EMPTY`: no governed evidence records are available.
- `BLOCKED`: the workflow entry cannot proceed.

Every bundle declares `forecast_execution_ready = false`. Assembly is not the same as a validated
numerical candidate.

## Validation

- Same-tenant BI, platform, market, and supplier records assemble correctly.
- BI, platform, external, and supplier cross-tenant records each fail closed.
- Wrong SKU/category targets fail closed.
- Missing inputs produce an explicit empty state.
- Inactive stores remain blocked.
- No forecast, LLM, alert, cart, or purchase action executes.

## Limitations and alerts

- No public endpoint accepts raw evidence records.
- No live BI, platform, market, supplier, or database adapter is connected here.
- Source-specific freshness SLA values still require approval.
- The bundle cannot yet become a `StoreCandidateContext`; inventory, retail price, model output, and
  other required numerical fields need a separate governed mapping.
- Do not interpret collected evidence as proof of forecast quality.

## Acceptance criteria

- All evidence remains tenant/store/target scoped and provenance-preserving.
- Missing evidence degrades visibly without invented replacements.
- External validity and conflicts are retained for later XAI.
- Forecast execution remains closed until a separate candidate-readiness gate passes.
