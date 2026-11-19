# ADR-0008 — Decoupled Hybrid Forecasting Without Direct ERP Dependency

## Status

**ACCEPTED** `[CONFIRMED]` on 2026-11-19

## Context

The project will not receive historical POS data and must not depend on direct ERP ingestion. The Business Intelligence department produces quantitative forecast outputs. TanitHub can supply store profiles, manager preferences, platform behavior, catalog and operational context, and selected intake exports. Tanit-Sense also collects external market signals such as weather, seasonality, web trends, social activity, local events, and influencer campaigns.

The previous architecture assigned end-to-end POS-based forecasting to Tanit-Sense. That ownership and data assumption are no longer valid.

## Decision

Tanit-Sense adopts a decoupled hybrid contract.

1. BI forecasts enter through a versioned, tenant-scoped result contract with store and SKU grain, horizon, quantiles, confidence or calibration metadata, generation time, data cutoff, model version, cold-start flag, and declared feature families.
2. Tanit-Sense does not require direct ERP or POS ingestion.
3. Deterministic platform ML may combine BI outputs with TanitHub-owned signals, store characteristics, manager-configured constraints, and normalized external market signals.
4. The system must detect overlapping BI and platform features to prevent double counting.
5. LLMs may contextualize evidence and explain edge cases. They cannot calculate or alter numerical forecasts, attribution values, constraints, quantities, or prices.
6. Missing or stale BI output routes to a governed platform-model path or an explicit insufficient-evidence state. An LLM cannot serve as a numerical fallback.
7. New stores carry a `COLD_START` state, wider uncertainty, and explicit evidence limitations.

## Consequences

### Positive

- BI retains ownership of enterprise forecasting expertise and historical data.
- Tanit-Sense differentiates itself through live market intelligence and store-aware decision support.
- New stores can be supported through explicit cold-start contracts and progressively calibrated evidence.
- Forecast provenance and double-counting controls become testable interface requirements.

### Trade-offs

- A formal BI result contract and ownership SLA are required.
- Platform ML cannot be evaluated as a complete forecasting system until BI outputs and outcome labels are available.
- Existing POS-specific ingestion, stockout reconstruction, and model-routing code requires a later migration plan.

## Supersedes

- ADR-0002 for required POS and inventory manifest assumptions
- ADR-0003 for Tanit-Sense ownership of the fixed Prophet, XGBoost, and Croston ensemble
