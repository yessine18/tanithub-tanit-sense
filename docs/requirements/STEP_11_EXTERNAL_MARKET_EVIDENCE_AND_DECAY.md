# Step 11 - External Market Evidence and Decay

> **Status:** `[IMPLEMENTED]` pending owner feedback  
> **Date:** 2026-11-23  
> **Scope:** Simulated provider boundary, freshness, decay, provenance, and conflict detection

## Purpose

Create the governed moving-market evidence layer that represents Tanit-Sense's main added value:
weather, seasonality, web trends, social activity, local events, and influencer signals. This step
does not connect live providers or convert signals directly into forecast quantities.

## Implemented evidence flow

`future provider adapter`

→ tenant/store/geography/entity filtering

→ validate direction, normalized score, confidence, validity window, source version, and
provenance

→ classify evidence as `FUTURE`, `ACTIVE`, or `EXPIRED`

→ apply the explicitly declared deterministic decay model

→ preserve original, decayed, and confidence-weighted normalized scores

→ block quantitative fusion when the feature family is undisclosed or evidence is unusable

→ flag opposing active evidence in the same feature family

→ expose freshness, decay, source version, and provenance in the POC

## Supported simulation decay policies

- `NONE`
- `LINEAR_TO_EXPIRY`
- `LINEAR_<hours>H`, such as `LINEAR_48H`
- `EXPONENTIAL_HALF_LIFE_<hours>H`

These formats are `[PROPOSED]` contract behavior for simulation and testing. Provider-specific
decay choices and thresholds remain `[TO VALIDATE]`.

## Boundaries

- Evidence scores remain normalized between -1 and 1.
- Confidence and decay remain visible separately.
- The evidence layer produces no forecast units, replenishment quantities, prices, or alert
priority.
- A future approved deterministic model may translate governed features into a platform
adjustment with an auditable contribution ledger.
- LLMs cannot estimate missing signals, decay, confidence, or numerical impact.
- No web, weather, social-media, influencer, or event API is connected.

## Validation

- Tests cover linear decay, future and expired evidence, undisclosed feature families, opposing
signals, tenant/store/geography isolation, direction consistency, unsupported decay, and zero
decay windows.
- The in-memory provider is a contract test adapter only.
- The dashboard shows simulated feature family, validity, decay, source version, and provenance.

## Acceptance criteria

- Every external signal has explicit source, time window, confidence, direction, and provenance.
- Expired or future evidence cannot enter quantitative fusion.
- Undisclosed feature families are blocked from quantitative fusion.
- Conflicting signals remain visible instead of being silently averaged.
- No live integration or automated quantity change is introduced.
