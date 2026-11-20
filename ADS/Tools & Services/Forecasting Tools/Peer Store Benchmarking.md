---
tags: [ads/tool, ads/domain/forecasting, ads/agent/cross-store, ads/agent/hybrid-forecast-xai]
cssclasses: [ads-note, ads-orange]
status: TO VALIDATE
---

# Peer Store Benchmarking

## Role
Creates approved, privacy-safe comparisons between a target store and a relevant cohort. It consumes precomputed de-identified cohort artifacts published by an authorized platform analytics process; it does not query live peer-tenant tables.

## Starts when
The cross-store agent requests peer context for cold-start, comparison, or anomaly review.

## Receives
- Target-store characteristics.
- Allowed cohort keys and minimum cohort size.
- Aggregated or anonymized peer features.
- Platform-approved cohort artifact identifier and version.
- Time range, category, freshness, and privacy rules.

## Main action
- Selects comparable peers deterministically.
- Calculates aggregate ranges, medians, similarity, and outlier direction.
- Rejects weak, stale, too-small, or non-comparable cohorts.

## Returns
Cohort definition, sample size, benchmark range, similarity score, confidence, limitations, and evidence reference.

**Example:** “Urban convenience stores in the same region show a peer median of 24 units, cohort size 12, medium similarity.”

## Next node
[[Cross-Store Intelligence Agent]], [[Store Decision Agent Template]], or [[Hybrid Forecast & XAI Agent]] when the feature contract allows it.

## Does not
- It does not expose named peer-store records.
- It does not bypass RLS or privacy thresholds.
- It does not perform live cross-tenant queries from the store workflow.
- It does not guarantee that the target store will follow the peer pattern.

> [!warning] To validate before implementation
> Cohort rules, minimum sample size, authorized aggregation pipeline, permitted cross-tenant aggregation, and opt-in/opt-out policy remain to be approved.
