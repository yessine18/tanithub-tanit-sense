# Step 13 - Outcome Feedback and Evaluation Contract

> **Status:** `[IMPLEMENTED]` pending owner feedback  
> **Date:** 2026-11-24  
> **Scope:** Future real-outcome labels and paired BI/hybrid evaluation; no live outcomes

## Purpose

Define how Tanit-Sense will evaluate the BI baseline and hybrid result after governed real
store-SKU outcomes become available. This step does not create labels, connect ERP/POS systems,
or claim forecast improvement.

## Governed outcome contract

Every outcome declares tenant, store, SKU, completed period, actual units, observation time,
approved source channel, source version, provenance, finality, and synthetic status.

Approved channels are limited to:

- BI-approved outcomes
- TanitHub-owned platform outcomes
- Approved intake exports

Direct ERP/POS ingestion is not part of the contract.

## Paired comparison flow

`one finalized real store-SKU outcome`

→ pair with BI and hybrid predictions for the same period

→ reject forecasts generated after the period begins

→ reject future data cutoffs, partial labels, synthetic labels, duplicates, and cross-tenant sets

→ evaluate BI P50 and hybrid P50 separately

→ compare WMAPE, bias, RMSE, tolerance coverage, and observed P90 upper coverage

→ preserve model versions, outcome provenance, cohort tags, and limitations

## Decision boundary

- Manager feedback and cart overrides remain decision feedback, not observed demand labels.
- Metric deltas describe the evaluated sample only.
- Model selection, rollout, and improvement claims remain blocked until sample-size, cohort,
  drift, and statistical policies are approved.
- Synthetic data may test workflow behavior but cannot support accuracy claims.

## Current POC state

The Data & evidence page shows `Waiting for governed real outcomes` and explains the blocked
states. No real outcome is loaded or persisted.

## Acceptance criteria

- Tenant/store/SKU scope and provenance are mandatory.
- Outcome periods must be complete before observation.
- Both forecasts must predate the evaluated period.
- BI and hybrid results are calculated separately from the same paired samples.
- Partial, synthetic, duplicate, and cross-tenant labels are rejected.
- Feedback is never silently converted into demand.
- Model-selection claims remain disabled.
