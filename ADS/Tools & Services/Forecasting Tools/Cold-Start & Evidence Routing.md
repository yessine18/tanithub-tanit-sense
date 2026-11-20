---
tags: [ads/tool, ads/domain/forecasting, ads/agent/orchestrator, ads/agent/hybrid-forecast-xai]
cssclasses: [ads-note, ads-orange]
status: CONFIRMED
---

# Cold-Start & Evidence Routing

## Purpose
Route sparse, stale, conflicting, or missing evidence without false precision.

## States
`READY`, `COLD_START`, `STALE`, `CONFLICTING_EVIDENCE`, `PLATFORM_MODEL_ONLY`, and `INSUFFICIENT_EVIDENCE`.

## Behavior
Widen uncertainty where justified, disclose evidence limits, require review where policy demands it, and prohibit fabricated fallbacks.

## Used by
[[Global Orchestrator Agent]], [[Hybrid Forecast & XAI Agent]]

## Starts when
Evidence is sparse, missing, stale, conflicting, or belongs to a new store.

**Example:** A newly registered store has preferences and location but no local outcome history.

## Receives
- Data coverage, BI availability, store maturity, freshness, conflicts, peer availability, and fallback eligibility.

## Main action
- Applies deterministic routing policy.
- Selects `READY`, `COLD_START`, `PLATFORM_MODEL_ONLY`, `STALE`, `CONFLICTING_EVIDENCE`, or `INSUFFICIENT_EVIDENCE`.

## Returns
Route, wider uncertainty/review requirements, and visible limitations.

## Next node
Approved forecast path, [[Cross-Store Intelligence Agent]], manager review, or stop state.

## Does not
- It does not invent store history.
- It does not hide low confidence or force a numerical result.
