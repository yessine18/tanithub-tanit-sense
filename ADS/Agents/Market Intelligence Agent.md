---
tags: [ads/agent, ads/agent/market-intelligence, ads/runtime/ovh]
color: orange
cssclasses: [ads-note, ads-orange]
status: CONFIRMED
---

# Market Intelligence Agent

## Mission
Continuously qualify moving local and web-market evidence that may contextualize store demand.

## Signal families
Seasonality, weather, holidays, Ramadan, local events, web/search trends, social activity, influencer campaigns, and permitted market indicators.

## Responsibilities
- Map evidence to geography, product/category, store context, and validity window.
- Record source, observation time, direction, magnitude, confidence, decay, and limitations.
- Separate observed evidence from inferred relevance.
- Flag overlap with feature families already present in BI results.
- Keep weak or unactionable signals in analytics instead of generating noisy alerts.

## Uses
[[External Market Evidence]], [[Contract & Provenance Validation]], [[Market Feature Qualification]], [[Provenance Audit & Observability]]

## Boundary
It supplies qualified evidence. It does not calculate or rewrite forecast quantities.

## Starts when
External context may help explain or adjust a store decision.

- Weather, seasonality, events, trends, social activity, or influencer evidence is available.
- A manager asks why local demand context changed.
- A scheduled market scan finds a new signal.

**Example:** A heatwave forecast near Barsha may be relevant to cold-drink categories for the next few days.

## Receives
- Normalized external observations and their sources.
- Store geography/catchment, product/category, and time window.
- BI feature-family disclosure so overlapping evidence can be detected.

## Main action
- Checks geographical and product relevance.
- Evaluates timing, confidence, validity, and decay.
- Detects overlap with signals already used by BI.
- Separates strong evidence from weak background noise.

## Returns
- Positive, negative, neutral, weak, or expired signal classification.
- Direction, relevance, confidence, evidence reference, and limitations.

## Next node
- [[Hybrid Forecast & XAI Agent]] receives approved numerical features.
- [[Explanation & Conversational Analytics Agent]] receives qualitative context.
- Weak signals stay in analytics instead of creating alerts.

## Does not
- It does not claim correlation proves causation.
- It does not directly calculate or rewrite forecast quantities.
- It does not use unsourced web claims as verified evidence.
