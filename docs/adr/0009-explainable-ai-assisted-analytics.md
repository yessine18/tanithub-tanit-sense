# ADR-0009 — Explainable AI and AI-Assisted Analytics Experience

## Status

**ACCEPTED** `[CONFIRMED]` on 2026-11-19

## Context

Store managers need to understand why a forecast or recommendation changed and what action it supports. Static KPI cards and LLM-written summaries do not provide enough evidence, interaction, or uncertainty communication.

## Decision

Tanit-Sense treats explainability and interactive analytics as product contracts.

1. Every forecast view exposes baseline source, model version, important drivers, direction and magnitude of adjustments, anomaly flags, confidence interval, freshness, cold-start state, and limitations.
2. Feature attribution values come from deterministic XAI methods or the BI contract. The LLM may translate them into plain language without changing them.
3. Dashboards support tenant-safe filtering, drill-down, comparison, time-range changes, evidence inspection, and conversational questions grounded in the same governed semantic layer.
4. Visuals must distinguish observed facts, BI outputs, platform adjustments, scenarios, and LLM explanations.
5. Accessibility, responsive behavior, export provenance, empty states, loading states, and partial-data states are acceptance criteria.
6. AI answers cite the dashboard data slice, filters, timestamps, and evidence used.

## Consequences

### Positive

- Managers can verify recommendations and recognize uncertainty.
- XAI becomes testable and auditable rather than decorative prose.
- Conversational analytics and visual dashboards share a single evidence model.

### Trade-offs

- BI and platform models must expose attribution and calibration metadata.
- Visual and conversational outputs require consistency tests and accessibility review.
- XAI values can be misunderstood without careful direction, units, and baseline labels.
