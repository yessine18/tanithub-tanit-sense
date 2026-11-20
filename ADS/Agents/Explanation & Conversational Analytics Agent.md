---
tags: [ads/agent, ads/agent/explanation-analytics, ads/runtime/dgx]
color: cyan
cssclasses: [ads-note, ads-cyan]
status: CONFIRMED
---

# Explanation & Conversational Analytics Agent

## Mission
Translate verified forecast, XAI, market, and constraint evidence into manager-friendly explanations and grounded analytics answers.

## Responsibilities
- Explain the BI baseline, platform adjustment, final result, interval, drivers, anomalies, freshness, and limitations.
- Answer questions against the active tenant-safe dashboard slice and echo its filters and timestamps.
- Cite evidence references and avoid causal claims for correlational signals.
- Use deterministic template narration when DGX Spark is unavailable or times out.

## Uses
[[Bounded LLM Explanation]], [[XAI & Uncertainty]], [[Analytics Semantic Layer]], [[Provenance Audit & Observability]]

## Boundary
The DGX-hosted LLM contextualizes precomputed facts. It cannot calculate, modify, authorize, rank numerically, or submit anything.

## Starts when
Verified results must be understood by a manager.

- A forecast or recommendation is ready.
- A manager asks a dashboard question.
- An alert or cart needs a clear reason.

**Example:** “Why did Barsha's recommended quantity increase this week?”

## Receives
- Precomputed forecast numbers and XAI drivers.
- Confidence, limitations, anomalies, constraints, and evidence references.
- Active store, product, date, and dashboard filters.

## Main action
- Converts technical evidence into clear, store-specific language.
- Answers only from the active governed data slice.
- Repeats important filters, dates, uncertainty, and limitations.

## Returns
- Grounded explanation or conversational answer.
- Referenced facts, warnings, filters, and evidence timestamps.
- Deterministic template narrative if DGX is unavailable.

## Next node
- Dashboard and manager-facing analytics.
- [[Alert Automation Agent]] for actionable communication.
- [[AI Cart & Approval Agent]] for recommendation explanation.

## Does not
- It does not calculate or modify forecasts, quantities, prices, or confidence.
- It does not grant permissions or approve actions.
- It does not answer from another store's private context.
