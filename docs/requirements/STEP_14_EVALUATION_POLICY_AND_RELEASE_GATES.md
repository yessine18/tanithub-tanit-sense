# Step 14 - Evaluation Policy and Release Gates

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-24
> **Date:** 2026-11-24  
> **Scope:** Configurable evidence-readiness policy; no production release authorization

## Purpose

Define the deterministic gates that must pass before a BI-versus-hybrid evaluation can be sent
to the project owner for review. Step 14 does not choose production threshold values, select a
statistical framework, or authorize deployment.

## Configurable policy

An approved policy must explicitly provide:

- Overall and required cohort names
- Minimum total and per-cohort sample counts
- Maximum permitted evidence age
- Expected BI and hybrid model versions
- Maximum permitted WMAPE and absolute-bias regression
- Minimum hybrid P90 upper coverage
- Required drift-check names
- Whether stakeholder-approved statistical validation is required
- Owner identity and approval timestamp

There are no production threshold defaults. Values used in unit tests are controlled fixtures,
not business decisions.

## Deterministic release-readiness flow

`approved policy + paired cohort reports + drift checks + optional statistical validation`

→ validate tenant scope, uniqueness, timestamps, model versions, and evidence freshness

→ verify overall and required cohort sample coverage

→ apply configured performance, coverage, and drift thresholds

→ require configured statistical validation where enabled

→ emit `BLOCKED` with reason codes or `ELIGIBLE_FOR_OWNER_REVIEW`

## Hard boundary

Even a fully passing gate declares:

- Human owner review is required
- Automatic release is forbidden
- Production release is not authorized

## Current POC state

The Data & evidence page displays `Release gate: BLOCKED` because no approved production policy
or governed real-outcome cohort exists.

## Open decisions

- `[OPEN]` Production cohort definitions and overlap rules
- `[OPEN]` Minimum total and cohort sample counts
- `[OPEN]` Permitted error regression and coverage thresholds
- `[OPEN]` Drift metrics, reference windows, and thresholds
- `[OPEN]` Statistical method and decision criterion
- `[OPEN]` Release approvers, rollback, monitoring period, and audit retention

## Acceptance criteria

- Draft or retired policies cannot unlock review.
- Missing, stale, future, duplicate, or cross-tenant evidence fails closed.
- Missing cohorts, model-version mismatch, inadequate samples, metric regression, poor coverage,
  drift failure, or required statistical failure produces explicit reason codes.
- Passing evidence becomes eligible only for owner review.
- No threshold is silently treated as confirmed production policy.

### Next

- Step 15: require explicit owner review and define staged rollout, rollback, and monitoring controls.
