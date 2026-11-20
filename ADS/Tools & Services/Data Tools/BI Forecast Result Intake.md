---
tags: [ads/tool, ads/domain/data, ads/agent/evidence-intake]
cssclasses: [ads-note, ads-blue]
status: CONFIRMED
---

# BI Forecast Result Intake

## Purpose
Receive BI-owned quantitative results through a versioned, tenant-scoped contract; never through direct ERP or POS ingestion.

## Contract
Tenant, store, SKU/category, horizon, generated time, cutoff, model version, quantiles, confidence/calibration, cold-start flag, units, and included feature families.

## Output
Accepted BI baseline, quarantined record with stable error codes, or explicit missing/stale state.

## Used by
[[Evidence Intake Agent]], [[Hybrid Forecast & XAI Agent]]

## Starts when
A new BI forecast batch/result arrives or a store workflow requests the latest BI baseline.

- Batch ingestion, API delivery, or approved intake file.
- Refresh after a newer BI model/version becomes available.

**Example:** BI sends a seven-day P50/P90 result for one store-category pair.

## Receives
- Tenant, store, SKU/category, horizon, generated time, and data cutoff.
- Quantiles, confidence/calibration, model version, units, cold-start flag, and included feature families.

## Main action
- Validates the contract, timestamps, grain, units, identity, and duplicate status.
- Checks whether the result is current and usable for the requested horizon.

## Returns
- Trusted BI baseline ready for hybrid fusion.
- Or missing, stale, invalid, duplicate, or quarantined status with a clear reason.

## Next node
[[Evidence Intake Agent]], then [[Hybrid Forecast Fusion]].

## Does not
- It does not connect to ERP/POS.
- It does not recreate or change the BI department's forecast.
