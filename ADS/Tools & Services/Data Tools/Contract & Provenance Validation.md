---
tags: [ads/tool, ads/domain/data, ads/agent/orchestrator, ads/agent/evidence-intake, ads/agent/market-intelligence]
cssclasses: [ads-note, ads-blue]
status: CONFIRMED
---

# Contract & Provenance Validation

## Purpose
Validate tenant, schema, grain, units, identifiers, timestamps, versions, freshness, feature-family disclosure, and batch identity.

## Deterministic behavior
Hash and deduplicate batches, reject cross-tenant or future-cutoff records, quarantine invalid records, and preserve valid independent records.

## Output
Typed quality state: accepted, stale, conflicting, quarantined, missing, or insufficient evidence.

## Used by
[[Global Orchestrator Agent]], [[Evidence Intake Agent]], [[Market Intelligence Agent]]

## Starts when
Any BI, store, platform, market, peer, or feedback record enters the workflow.

**Example:** A BI record is checked before it can influence Barsha's forecast.

## Receives
- Record payload, contract type, source metadata, tenant/store scope, and expected grain/units.

## Main action
- Checks required fields, tenant ownership, identifiers, grain, units, timestamps, cutoff, freshness, version, and duplicates.
- Quarantines only the affected invalid records.

## Returns
- Accepted typed record with quality/freshness labels.
- Or stable rejection/quarantine error while unrelated valid records continue.

## Next node
The relevant evidence, market, peer, or forecasting node.

## Does not
- It does not interpret market meaning.
- It does not calculate forecasts or silently repair corrupt values.
