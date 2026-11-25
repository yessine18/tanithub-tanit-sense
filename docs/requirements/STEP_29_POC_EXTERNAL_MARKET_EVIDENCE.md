# Step 29 - POC External-Market Evidence

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Development-only synthetic market evidence with freshness, decay, and provenance

## Purpose

Demonstrate the moving-market evidence boundary that differentiates Tanit-Sense from a static
forecast, while keeping all values synthetic and preventing qualitative evidence from silently
changing forecast quantities.

## Simulated evidence

The `POC-SKU-001` fixture now includes:

1. A positive synthetic web-trend signal.
2. A neutral synthetic local-weather context.

Each record carries:

- tenant, store, region, and SKU scope assigned at runtime;
- feature family and evidence type;
- direction, normalized score, and confidence;
- observed, valid-from, and expiry times;
- deterministic decay model;
- source URI, source version, and provenance reference.

## Freshness and decay

- Both fixture records are active at execution time.
- Web trends use linear decay toward expiry.
- Weather uses no decay during its shorter validity window.
- Future or expired records remain visible but unusable for quantitative fusion.
- Opposing active signals in the same feature family continue to trigger conflict handling.

## Forecast and XAI propagation

The candidate, deterministic forecast, and XAI contracts now carry a shared market-evidence list:

- evidence identifier;
- feature family;
- freshness state;
- confidence;
- decay factor;
- confidence-weighted score;
- source version;
- provenance reference;
- expiry time.

Forecast and XAI result validation fails if these market artifacts differ.

The platform model's synthetic web-trend driver references the corresponding external-evidence
provenance. External evidence is contextual metadata; it does not independently add units to the
36–54 unit simulated forecast.

## Safety boundaries

- Controlled by `ENABLE_POC_EXTERNAL_MARKET_EVIDENCE`.
- Available only through the development-only POC provider.
- Production and staging still use no POC provider.
- Browser clients cannot submit or alter market records.
- No live web, weather, social-media, trend, or influencer API is called.
- No LLM converts market text or scores into quantities.

## Validation

- Fixture direction, score, interval, source, and uniqueness rules are validated.
- Runtime evidence is scoped to the authenticated tenant/store/region/SKU.
- Active evidence receives deterministic freshness and decay assessment.
- Driver provenance links to the relevant market record.
- Forecast and XAI expose identical market evidence.
- The platform forecast quantity and cold-start status remain unchanged.

## Limitations and alerts

- All market records, sources, scores, and timing are synthetic.
- This does not prove live-market accuracy, provider licensing, reliability, or forecast uplift.
- Real provider allowlists, refresh SLAs, storage, deduplication, licensing, and calibration remain
  `[OPEN]`.
- The frontend does not yet render the backend market metadata.
- Never enable the POC provider in staging or production.

## Acceptance criteria

- Market evidence is explicit, scoped, freshness-aware, decayed, versioned, and provenance-linked.
- Market context reaches forecast and XAI without ungoverned numerical influence.
- Forecast/XAI market metadata cannot diverge.
- Disabling the flag removes the synthetic market records without breaking the workflow.
