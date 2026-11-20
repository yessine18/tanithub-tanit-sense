---
tags: [ads/tool, ads/domain/data, ads/agent/evidence-intake, ads/agent/market-intelligence]
cssclasses: [ads-note, ads-blue]
status: CONFIRMED
---

# External Market Evidence

## Purpose
Normalize seasons, weather, events, web/search trends, social signals, and influencer activity into auditable evidence.

## Contract
Source, geography, entity mapping, observed time, validity window, direction, magnitude, confidence, decay, provenance, and limitations.

## Output
Qualified evidence records or an explicitly disclosed absence. Missing evidence is never replaced by an LLM estimate.

## Used by
[[Evidence Intake Agent]], [[Market Intelligence Agent]], [[Hybrid Forecast & XAI Agent]]

## Starts when
A workflow requests current external context for a store, geography, category, and period.

- Scheduled market collection or an on-demand store analysis.

**Example:** Request weather, Ramadan calendar, and search-trend evidence for Barsha and beverages.

## Receives
- Approved source observations for weather, seasons, events, web/search, social, and influencer activity.
- Geography, entity mapping, observation time, and validity window.

## Main action
- Normalizes sources, time-aligns observations, and attaches confidence, direction, decay, and limitations.

## Returns
- Source-linked market observations.
- Or unavailable, expired, weak, or unmapped evidence state.

## Next node
[[Market Intelligence Agent]] and [[Market Feature Qualification]].

## Does not
- It does not invent unavailable evidence.
- It does not decide the forecast effect by itself.
