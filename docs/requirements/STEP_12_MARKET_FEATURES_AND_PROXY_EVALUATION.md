# Step 12 - Market Features and Proxy Evaluation

> **Status:** `[IMPLEMENTED]` pending owner feedback  
> **Date:** 2026-11-23  
> **Scope:** Unit-free deterministic feature vectors and unlabeled readiness/stability metrics

## Purpose

Transform governed Step 11 market evidence into model-ready normalized features without training
a forecasting model, creating demand quantities, or claiming accuracy without historical outcome
labels.

## Implemented feature flow

`fresh, disclosed, non-conflicting market evidence`

→ enforce tenant/store/entity scope

→ group by declared feature family

→ confidence-weight normalized active evidence

→ preserve source count, freshest observation, evidence references, and source versions

→ emit `AVAILABLE`, `CONFLICTING`, or `NO_USABLE_EVIDENCE`

→ produce a unit-free market feature vector

## Proxy evaluation

The following metrics are available without sales labels:

- Active-evidence ratio
- Feature-family disclosure ratio
- Provenance completeness ratio
- Quantitatively usable evidence ratio
- Expected-family coverage ratio
- Conflicting-family count
- Missing expected families
- Normalized feature movement between two governed snapshots
- Added, removed, or newly conflicting feature families

Every readiness and stability report declares:

- `outcome_labels_available=false`
- `proxy_metrics_only=true`
- `accuracy_claims_permitted=false`

## Accuracy boundary

- WMAPE, bias, RMSE, tolerance coverage, calibration, and forecast improvement require governed
real outcome labels.
- Synthetic or unlabeled inputs now fail the governed accuracy-evaluation entry point.
- Feature readiness and stability must never be presented as forecast accuracy.
- Market feature vectors explicitly declare that they do not produce forecast units.

## POC experience

The moving-market evidence panel now shows simulated feature disclosure, freshness coverage,
conflict status, and `Forecast accuracy: Unavailable · no outcome labels`.

## Validation

- Tests cover deterministic aggregation, missing families, conflicts, tenant isolation, readiness
ratios, snapshot stability, added/removed families, and accuracy gating.
- No historical sales, BI results, live providers, model training, or real persistence is used.

## Acceptance criteria

- No conflicting feature receives an aggregate value.
- No missing family is silently converted to zero evidence.
- Feature vectors remain normalized and unit-free.
- Proxy reports cannot authorize accuracy claims.
- Accuracy evaluation rejects missing or synthetic outcome labels.
