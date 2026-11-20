---
tags: [ads/tool, ads/domain/forecasting, ads/agent/hybrid-forecast-xai]
cssclasses: [ads-note, ads-orange]
status: CONFIRMED
---

# Hybrid Forecast Fusion

## Purpose
Combine an accepted BI baseline with approved platform and external features using deterministic rules or trained ML.

## Behavior
Prevent double counting, preserve component provenance, and produce baseline, platform adjustment, final quantiles, confidence tier, and model/rule version.

## Fallback
Missing BI routes only to an approved platform model or `INSUFFICIENT_EVIDENCE`; never to an LLM-generated number.

## Used by
[[Hybrid Forecast & XAI Agent]]

## Starts when
Valid BI, platform, store, peer, and market evidence is ready for calculation.

**Example:** BI predicts 30 units; approved store/market features support a deterministic +4 adjustment.

## Receives
- BI baseline when available, approved platform/peer/market features, overlap ledger, model version, and calibration metadata.

## Main action
- Prevents double counting.
- Runs deterministic fusion or approved ML and records every contribution.

## Returns
BI baseline, platform adjustment, final quantiles, confidence tier, and contribution ledger.

## Next node
[[XAI & Uncertainty]], [[Operational Constraint Solver]], and the explanation agent.

## Does not
- It does not use an LLM for numbers.
- It does not create a fallback quantity without an approved model and sufficient evidence.
