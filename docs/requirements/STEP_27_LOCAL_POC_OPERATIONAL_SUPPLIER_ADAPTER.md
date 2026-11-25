# Step 27 - Local POC Operational and Supplier Adapter

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Packaged synthetic read adapter for development only; no protected data or live services

## Purpose

Provide the first trusted server-side input adapter for the authenticated workflow API without
introducing direct ERP access, browser-supplied numbers, real supplier integration, or false forecast
claims.

## Packaged fixture

The package contains one controlled SKU: `POC-SKU-001`.

Its fixture declares:

- `synthetic_only = true`;
- `accuracy_claims_permitted = false`;
- fixture and source versions;
- explicit operational inventory values;
- retail price and lead-time variability;
- supplier pack, MOQ, wholesale price, availability, and delivery lead time.

No BI result, platform forecast, market signal, or observed demand is included.

## Adapter behavior

- Works only when `ENVIRONMENT=development` and `ENABLE_POC_WORKFLOW_INPUTS=true`.
- Requires an explicit SKU workflow target.
- Supports only SKUs present in the validated fixture.
- Re-scopes the tenant/store fields from the authenticated store-agent context.
- Generates explicit `poc-fixture` provenance.
- Returns operational and supplier contracts through the internal provider port.
- Never reads or modifies `data/`.

## Production boundary

- Staging and production always select the unavailable provider.
- Enabling the environment flag cannot bypass the development-only check.
- Unknown SKUs fail closed; there is no generic numerical fallback.
- The public API still cannot submit operational or supplier values.

## Current workflow result

The full local request can now execute through authentication, rate limiting, context, evidence
assembly, candidate readiness, and immutable persistence. It ends with:

- `BLOCKED`;
- `NO_QUANTITATIVE_SOURCE`;
- no forecast or XAI quantity;
- no LLM, cart, approval, or purchase action.

This is intentional because neither BI output nor a deterministic platform forecast exists.

## Validation

- Fixture schema, unique SKU, MOQ/pack compatibility, and simulation flags are validated.
- Runtime records inherit only the authenticated tenant and store.
- Production usage and unknown SKUs fail closed.
- Local API execution persists an honest blocked result.
- Provider selection is development-only.
- Existing production, authentication, rate-limit, and workflow tests remain valid.

## Limitations and alerts

- Only `POC-SKU-001` is supported.
- Values are synthetic and cannot support accuracy, BI, inventory, or supplier claims.
- The current POC frontend does not call this endpoint.
- No real operational freshness or supplier-selection policy is implemented.
- Do not copy fixture values into production configuration.

## Acceptance criteria

- Local workflow inputs come from a validated server-owned fixture, never the browser.
- Every returned record is scoped to the authenticated store and carries simulation provenance.
- Production and staging cannot select the adapter.
- Missing quantitative forecasting input remains an explicit blocker.
