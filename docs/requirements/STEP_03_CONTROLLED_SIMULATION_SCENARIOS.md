# Step 3 - Controlled Simulation Scenarios

> **Status:** `[CONFIRMED]` accepted 2026-11-23  
> **Date:** 2026-11-23  
> **Scope:** Synthetic contract and workflow fixtures only

## Purpose

Provide stable inputs for backend, analytics, XAI, alert, cart, and UX development while governed BI results and real integrations are unavailable.

The fixtures are synthetic. They cannot prove forecast accuracy, model improvement, or business value.

## Scenario coverage

| Scenario | Expected state | Cart behavior |
|---|---|---|
| Fresh BI plus platform evidence | `READY` | Proposal allowed; manager approval required |
| BI-declared new store | `COLD_START` | Proposal allowed with visible uncertainty |
| BI missing, approved platform fallback available | `COLD_START` | Proposal allowed and clearly labelled platform-only |
| BI result expired | `STALE` | Cart blocked |
| BI and market evidence conflict | `CONFLICTING_EVIDENCE` | Cart blocked for review |
| BI and platform forecast both unavailable | `INSUFFICIENT_EVIDENCE` | Cart blocked; no invented quantity |

## Controls

- The dataset uses a fixed date, deterministic UUIDs, versions, quantities, and expected results.
- Each profile and forecast is tenant/store scoped.
- Expected forecast state, final interval, cart status, and zero-order behavior are tested.
- The fixture explicitly declares `synthetic_only = true` and `accuracy_claims_permitted = false`.
- The fixture is package-owned under `src/tanit_sense/simulation/fixtures/`; protected `data/` content is not used or changed.
- LLM access is replaced by an offline fallback during tests. Numerical results remain deterministic.

## Files

- `src/tanit_sense/simulation/scenarios.py`: strict dataset and scenario validation.
- `src/tanit_sense/simulation/fixtures/v1/scenarios.json`: controlled v1 scenario data.
- `tests/unit/test_simulation_scenarios.py`: coverage and orchestration expectations.

## Acceptance criteria

- All six scenarios load through strict v1.0 contracts.
- Normal and governed cold-start paths can prepare proposals without submitting orders.
- Stale, conflicting, and insufficient-evidence paths produce zero replenishment quantities.
- Missing BI never triggers an LLM-generated numerical replacement.
- No file inside `data/` is modified.
