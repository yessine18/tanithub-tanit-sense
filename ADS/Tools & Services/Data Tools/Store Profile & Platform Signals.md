---
tags: [ads/tool, ads/domain/data, ads/agent/evidence-intake, ads/agent/hybrid-forecast-xai]
cssclasses: [ads-note, ads-blue]
status: CONFIRMED
---

# Store Profile & Platform Signals

## Purpose
Provide TanitHub-owned store characteristics, platform behavior, local patterns, and operational constraints.

## Semantics
Stable profile facts, observed platform events, manager preferences, and constraints remain separate. Preferences personalize objectives and cart behavior; they are not observed demand.

## Output
Tenant-scoped, time-stamped, versioned store context with freshness and source labels.

## Used by
[[Evidence Intake Agent]], [[Hybrid Forecast & XAI Agent]], [[AI Cart & Approval Agent]]

## Starts when
A store agent needs current store-specific context.

- Login/dashboard request, scheduled run, preference change, or cart recalculation.

**Example:** Barsha's catchment, store type, weekly delivery, and conservative risk setting are requested.

## Receives
- Store identity, location, catchment, type, and operating pattern.
- Platform activity and observed local signals.
- Manager preferences, budget, MOQ, delivery, and cart settings.

## Main action
- Separates stable facts, observed behavior, preferences, and constraints.
- Adds source, effective date, freshness, and profile version.

## Returns
A tenant-scoped, time-stamped store context used for personalization and constraints.

## Next node
[[Store Agent Context Builder]], [[Hybrid Forecast & XAI Agent]], or [[AI Cart & Approval Agent]].

## Does not
- It does not treat preferences as customer demand.
- It does not load another store's private profile.
