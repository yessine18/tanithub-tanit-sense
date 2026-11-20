---
tags: [ads/tool, ads/domain/xai, ads/agent/hybrid-forecast-xai, ads/agent/explanation-analytics]
cssclasses: [ads-note, ads-orange]
status: CONFIRMED
---

# XAI & Uncertainty

## Purpose
Produce the numerical explanation evidence required by every forecast and recommendation.

## Output
BI baseline, platform adjustment, final interval, positive and opposing drivers, attribution units and baseline, anomaly flags, confidence, freshness, cold-start status, and limitations.

## Rule
Attributions come from deterministic XAI or the BI contract. The LLM may translate but never calculate or alter them.

## Used by
[[Hybrid Forecast & XAI Agent]], [[Explanation & Conversational Analytics Agent]], [[AI Cart & Approval Agent]]

## Starts when
A forecast or recommendation needs evidence, confidence, and limitations.

**Example:** The manager needs to see that weather added demand while a delivery constraint reduced the order quantity.

## Receives
- Forecast baseline/final values, model output, feature contributions, quality state, freshness, and anomalies.

## Main action
- Calculates prediction interval, confidence tier, driver direction/magnitude, anomalies, and limitations.
- Formats chart-ready positive and negative drivers.

## Returns
Machine-readable XAI package showing what changed, why, uncertainty, and missing evidence.

## Next node
Explanation, dashboard, alerts, and cart presentation.

## Does not
- It does not use the LLM to create attribution values.
- It does not claim correlation is causation.
