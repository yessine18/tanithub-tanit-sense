# Step 23 - Governed Candidate-Readiness Gate

> **Status:** `[COMPLETED - AWAITING OWNER ACCEPTANCE]`
> **Date:** 2026-11-25
> **Scope:** Evidence-to-candidate mapping; no live adapters or workflow execution

## Purpose

Define the exact fail-closed boundary that converts a tenant-safe evidence bundle into the existing
deterministic `StoreCandidateContext`. The gate either returns one fully scoped numerical candidate
or exact blockers. It never fills missing values with invented zeros or asks an LLM for numbers.

## Required inputs

- One authenticated store/SKU workflow scope.
- One approved operational snapshot containing explicit inventory, retail price, lead-time
  variability, budget remainder, source version, timestamp, and provenance.
- Exactly one applicable supplier constraint containing pack, MOQ, wholesale price, availability,
  lead time, and validity date.
- One current BI result, or one current deterministic standalone platform forecast.
- An optional deterministic platform adjustment when a BI baseline exists.

## Numerical source modes

- `BI result only`: the BI forecast becomes the baseline with no platform adjustment.
- `BI_ADJUSTMENT`: a deterministic platform model supplies an adjustment, drivers, confidence, and
  provenance alongside the BI baseline.
- `STANDALONE_FORECAST`: a deterministic platform model supplies p50, p90, horizon, confidence, and
  provenance when BI is unavailable. The later forecast state remains cold-start.

Standalone and adjustment modes cannot be mixed. Platform outputs explicitly declare
`producer_type = DETERMINISTIC_MODEL`.

## Fail-closed blockers

- Blocked or empty evidence assembly.
- Non-SKU workflow target.
- Missing operational snapshot or supplier constraint.
- Multiple BI results or supplier constraints without an approved selection rule.
- No quantitative BI/platform source.
- Stale quantitative source.
- Requested/received horizon mismatch.
- Platform mode inconsistent with BI availability.
- Cross-tenant, cross-store, or wrong-SKU operational/model input.

## Candidate mapping

- Inventory comes only from the approved operational snapshot.
- Pack, MOQ, wholesale price, stock availability, and mean lead time come from supplier terms.
- BI/platform numbers and drivers retain model versions and provenance references.
- External feature conflicts remain explicit in the candidate.
- Manager preferences are not mapped into demand values.
- No browser input, LLM output, or direct ERP dependency supplies a quantity.

## Additional correction

The platform-only forecast contract now carries its explicit horizon. The hybrid forecast no longer
silently assumes seven days when the approved platform model supplies another horizon.

## Validation

- A current BI result and governed operational inputs produce a valid candidate.
- Missing all quantitative sources blocks without a zero fallback.
- A standalone platform forecast produces the correct cold-start quantity and horizon.
- Ambiguous BI results and stale platform outputs fail closed.
- Cross-tenant operational snapshots are rejected.
- Existing hybrid and controlled-scenario behavior remains compatible.

## Limitations and alerts

- No API endpoint accepts operational snapshots or platform-model outputs yet.
- No live model, inventory, pricing, supplier, BI, or database adapter is connected.
- Supplier-selection policy for multiple eligible suppliers remains `[OPEN]`.
- Source-specific operational freshness SLA remains `[OPEN]`.
- Candidate readiness authorizes deterministic evaluation only; it does not authorize a cart or
  purchase.

## Acceptance criteria

- A candidate exists only when its quantitative and constraint inputs are explicit and traceable.
- Missing, ambiguous, stale, mismatched, or cross-tenant inputs return blockers.
- Platform-only cold-start forecasting preserves its declared horizon.
- LLMs and manager preferences cannot create numerical demand inputs.
