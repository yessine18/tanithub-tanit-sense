# Step 7 - Deterministic Hybrid Decision Slice

> **Status:** `[IMPLEMENTED]` pending owner feedback  
> **Date:** 2026-11-23  
> **Scope:** Simulated, deterministic BI/platform fusion and XAI evidence

## Purpose

Create the quantitative core that can be tested before real BI results arrive. No live BI,
database, ERP/POS, external-signal, or LLM integration is introduced.

## Implemented flow

`validated candidate contract`

→ determine `READY`, `COLD_START`, `STALE`, `CONFLICTING_EVIDENCE`, or
`INSUFFICIENT_EVIDENCE`

→ preserve the BI baseline when available

→ apply only the declared deterministic platform adjustment

→ prevent disclosed BI/platform feature-family overlap

→ produce final quantiles, conservative confidence, drivers, anomaly flags, provenance,
and limitations

→ send the completed numerical evidence to constraints, explanations, alerts, and carts

## Overlap control

- `EXCLUDE_IF_BI_USED`: removes a platform driver contribution when BI already uses its
  feature family.
- `RESIDUALIZED`: keeps an overlapping driver only when its contribution was calculated
  after removing the BI-covered effect.
- `INDEPENDENT`: keeps a contribution declared independent by the deterministic producer.
- An undisclosed feature family stays visible with a limitation and anomaly flag; it is not
  silently presented as verified non-overlap.

The permitted overlap policy for each production signal remains `[TO VALIDATE]` with the BI
department and model owner.

## Degraded behavior

- Missing BI plus an approved platform forecast produces an explicit `COLD_START` result.
- Missing all quantitative sources produces zero quantities and
  `INSUFFICIENT_EVIDENCE`.
- Stale or conflicting evidence remains explainable but cannot prepare a cart.
- A future BI data cutoff is rejected.
- LLMs never calculate or replace quantities, confidence, or feature contributions.

## Validation

- Unit tests cover fresh fusion, overlap exclusion, residualized overlap, undisclosed feature
  families, future cutoffs, platform fallback, and no-evidence abstention.
- All six controlled scenarios continue through the real orchestration path.
- Existing cart, manager-approval, alert, and dashboard behavior remains unchanged.

## Acceptance criteria

- Numerical fusion is a reusable deterministic module, not inline LLM or UI logic.
- Every result identifies sources, versions, state, confidence, drivers, and limitations.
- No missing source is silently replaced.
- No disclosed overlapping driver is counted twice by default.
