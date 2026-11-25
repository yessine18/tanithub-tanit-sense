# Step 24 - Deterministic Forecast and XAI Graph

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Internal deterministic LangGraph slice; no LLM, alert, cart, or purchasing nodes

## Purpose

Connect the governed candidate-readiness result to the existing deterministic BI/platform fusion and
XAI functions through a small, isolated orchestration graph. This produces a traceable quantitative
artifact only when the readiness gate succeeds.

## Graph flow

`candidate readiness gate`

→ blocked candidates stop at `END`

→ ready candidates enter deterministic hybrid fusion

→ deterministic XAI packaging

→ completed forecast/XAI result

## Completed output

- Original workflow-run and trace identifiers.
- Tenant, store, and SKU scope inherited from the candidate.
- BI baseline, deterministic platform adjustment or standalone platform forecast.
- Final p50/p90, confidence, state, models, drivers, anomalies, and limitations.
- XAI source summary, driver direction, interval, evidence references, and source versions.
- Candidate and forecast provenance references.

## Blocked output

- Original workflow-run and trace identifiers.
- Exact candidate-readiness blockers and limitations.
- No forecast or XAI artifact.
- `quantitative_output_produced = false`.

## Consistency enforcement

A completed result is invalid unless forecast and XAI match on:

- tenant, store, and SKU;
- p50/interval-low and p90/interval-high;
- confidence score.

## Explicit exclusions

Every result declares that this graph did not:

- use an LLM;
- emit an alert;
- prepare a cart;
- authorize purchasing.

The existing full restock orchestrator remains separate and is not invoked by this step.

## Validation

- A ready candidate runs deterministic fusion followed by XAI.
- Workflow and trace identifiers remain unchanged.
- Quantities and confidence are identical between forecast and XAI.
- A blocked candidate exits before forecast or XAI creation.
- No generative or commercial side effect is reachable.
- Existing candidate, hybrid, XAI, and controlled-scenario tests remain valid.

## Limitations and alerts

- No public API endpoint invokes this graph yet.
- Results and traces are not durably persisted.
- No live BI, platform-model, inventory, supplier, or market adapter is connected.
- Completion means deterministic calculation succeeded; it does not mean the result is accurate,
  approved for release, or approved for purchasing.

## Acceptance criteria

- Only ready candidates reach deterministic fusion.
- Every completed numerical result has a matching deterministic XAI artifact.
- Blocked readiness cannot create numerical or XAI output.
- LLM, alert, cart, approval, and purchase authority remain outside the graph.
