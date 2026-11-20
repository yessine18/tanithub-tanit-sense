---
tags: [ads/agent, ads/agent/evidence-intake, ads/runtime/ovh]
color: teal
cssclasses: [ads-note, ads-teal]
status: CONFIRMED
---

# Evidence Intake Agent

## Mission
Build a validated, point-in-time evidence bundle from approved inputs without direct ERP or POS ingestion.

## Governed inputs
- [[BI Forecast Result Intake]]
- [[Store Profile & Platform Signals]]
- [[External Market Evidence]]
- [[Manager Feedback Capture]]
- Approved intake exports such as the protected project `data/` files

## Responsibilities
- Validate tenant, grain, units, identifiers, cutoff, horizon, versions, and freshness.
- Hash and deduplicate batches; quarantine invalid records without blocking unrelated stores.
- Disclose included feature families so hybrid fusion can prevent double counting.
- Never coerce missing facts to zero or ask an LLM to fabricate them.

## Uses
[[Contract & Provenance Validation]], [[BI Forecast Result Intake]], [[Store Profile & Platform Signals]], [[External Market Evidence]], [[Manager Feedback Capture]], [[Provenance Audit & Observability]]

## Starts when
The selected store agent needs trusted data for a decision.

- A forecast or dashboard request starts.
- New BI results, platform signals, or manager feedback arrive.
- Existing evidence must be refreshed or revalidated.

**Example:** The Barsha store agent asks for the latest BI result and store context for a seven-day category forecast.

## Receives
Approved inputs from governed sources.

- BI result files or API contracts.
- TanitHub platform signals and store-form fields.
- External evidence and manager feedback.
- Store, product/category, cutoff, and horizon requested.

## Main action
Creates one reliable, point-in-time evidence package.

- Validates tenant, schema, units, grain, timestamps, and source.
- Normalizes formats, removes duplicates, and aligns time windows.
- Labels missing, stale, conflicting, or quarantined records.

## Returns
- Accepted evidence records with provenance and freshness.
- Quality warnings and stable rejection reasons.
- Declared feature families to prevent double counting later.

## Next node
- [[Market Intelligence Agent]] interprets qualified external evidence.
- [[Cross-Store Intelligence Agent]] may add approved peer context.
- [[Hybrid Forecast & XAI Agent]] receives the validated numerical bundle.

## Does not
- It does not connect directly to ERP/POS.
- It does not replace missing values with guesses or zeros.
- It does not generate forecasts or manager explanations.
