---
tags: [ads/tool, ads/domain/market, ads/agent/market-intelligence]
cssclasses: [ads-note, ads-orange]
status: CONFIRMED
---

# Market Feature Qualification

## Purpose
Convert normalized external observations into deterministic, time-aligned feature candidates with relevance and overlap controls.

## Behavior
Map evidence to store/product scope, apply validity and decay, score data quality, and detect feature families already included by BI.

## Output
Versioned feature candidates, excluded-overlap ledger, and limitations.

## Used by
[[Market Intelligence Agent]], [[Hybrid Forecast & XAI Agent]]

## Starts when
Validated external observations must become forecast-ready features.

**Example:** A three-day heatwave may matter for cold drinks in one catchment but not for unrelated categories.

## Receives
- Qualified market observations, store/product mapping, time window, confidence, validity, and BI feature disclosure.

## Main action
- Applies relevance, time alignment, decay, and quality rules.
- Excludes or flags evidence already represented in BI features.

## Returns
Included/excluded features, reasons, versions, confidence, and overlap ledger.

## Next node
[[Hybrid Forecast Fusion]] and [[XAI & Uncertainty]].

## Does not
- It does not choose the final quantity.
- It does not turn weak context into strong numerical evidence.
