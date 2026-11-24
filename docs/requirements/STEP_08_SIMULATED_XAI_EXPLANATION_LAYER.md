# Step 8 - Simulated XAI Explanation Layer

> **Status:** `[IMPLEMENTED]` pending owner feedback  
> **Date:** 2026-11-23  
> **Scope:** Deterministic XAI evidence, bounded simulated narrative, and manager-facing provenance

## Purpose

Explain the Step 7 forecast without recalculating it. The manager sees the source, interval,
confidence, drivers, anomaly state, evidence references, freshness, and limitations before any
cart action.

## Implemented flow

`deterministic hybrid forecast`

→ package a tenant/store/SKU-scoped XAI artifact

→ separate positive and opposing drivers

→ preserve interval, confidence, source versions, evidence references, anomalies, cutoff, and
limitations

→ provide only this verified fact package to the simulated narrative layer

→ reject narratives that introduce an unverified number

→ use a deterministic template if the simulated LLM is offline, invalid, or numerically
inconsistent

## Manager experience

- The forecast interval appears before detailed drivers.
- Baseline, adjustment, and final result remain visually separate.
- Positive and opposing contributions keep their units and evidence references.
- The explanation panel shows source, evidence state, references, and the deterministic
numerical boundary.
- Stale, cold-start, conflicting, and insufficient-evidence states remain visible in text, not
only color.

## Boundaries

- The explanation cannot change forecasts, confidence, attribution, constraints, or cart
quantities.
- Driver language describes contribution or association, not causation.
- No real LLM, BI service, database, ERP/POS source, or external market feed is connected.
- Synthetic evidence validates workflow and clarity only; it does not prove forecast accuracy.

## Validation

- Tests verify numerical identity between forecast and XAI artifacts.
- Tests verify positive/opposing driver direction, provenance, and evidence references.
- Verified numbers and percentage forms are accepted.
- Invented numerical values trigger the deterministic fallback.
- All six controlled scenarios continue to pass through the orchestration path.

## Acceptance criteria

- A dedicated deterministic `node_xai` runs before constraints and narrative generation.
- Every card carries the governed XAI artifact used by its explanation.
- No unverified narrative number reaches the manager-facing card.
- The POC visibly communicates explanation provenance and numerical boundaries.
