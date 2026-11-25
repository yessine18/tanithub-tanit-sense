# Step 28 - Deterministic POC Platform Forecast

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Development-only synthetic platform forecast; no BI, LLM, or production model

## Purpose

Let the authenticated local POC execute the complete deterministic forecast/XAI path while BI
results remain unavailable. The adapter provides a clearly synthetic standalone platform forecast;
it does not imitate a BI result or make an accuracy claim.

## Simulated platform artifact

For `POC-SKU-001`, the validated fixture supplies:

- mode: `STANDALONE_FORECAST`;
- horizon: 14 days;
- p50: 36 units;
- p90: 54 units;
- confidence: 0.62;
- model version: `poc-platform-model-v1`;
- two synthetic feature drivers;
- deterministic-model producer label;
- fixture provenance and explicit limitations.

All values are synthetic and fixed for integration and UX testing.

## Execution result

The local workflow now passes through:

`authentication → rate limit → store context → POC provider → evidence assembly`

`→ candidate readiness → deterministic hybrid graph → XAI → immutable persistence`

The final result is:

- execution: `COMPLETED`;
- forecast state: `COLD_START`;
- BI baseline: unavailable;
- final interval: 36–54 simulated units over 14 days;
- XAI source: approved platform forecast with no BI baseline;
- LLM used: false;
- cart prepared: false;
- purchasing authorized: false.

## Safety boundaries

- Enabled only with development POC inputs.
- Controlled separately by `ENABLE_POC_PLATFORM_FORECAST`.
- Production and staging still select the unavailable provider.
- No BI record is generated.
- No preference is converted into demand.
- No browser-provided number reaches the model contract.
- Disabling the platform-forecast flag restores the explicit `NO_QUANTITATIVE_SOURCE` blocker.

## Validation

- Fixture interval, horizon, version, simulation flags, and driver schema are validated.
- Output is scoped to the authenticated tenant/store/SKU.
- Candidate readiness preserves the 14-day platform horizon.
- Forecast output and XAI interval match exactly.
- Local API execution persists a completed cold-start result.
- Existing operational-only blocked behavior remains testable with the forecast flag disabled.

## Limitations and alerts

- This is not a trained model, BI result, forecast benchmark, or accuracy demonstration.
- Drivers are synthetic and do not represent live web or market observations.
- Only `POC-SKU-001` is supported.
- The frontend does not yet display this backend result.
- Never enable the fixture in staging or production.

## Acceptance criteria

- Local execution can complete forecast and XAI without fabricating a BI baseline.
- The result remains explicitly cold-start, simulated, versioned, and provenance-linked.
- Disabling the simulation returns the honest missing-quantitative-source path.
- No LLM, cart, approval, or purchase side effect is introduced.
