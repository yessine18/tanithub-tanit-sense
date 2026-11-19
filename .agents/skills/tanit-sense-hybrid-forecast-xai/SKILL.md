---
name: tanit-sense-hybrid-forecast-xai
description: Design or review Tanit-Sense hybrid forecasting that combines BI results, TanitHub platform signals, external market evidence, deterministic ML, and explainable AI. Use for forecast contracts, fusion logic, cold-start behavior, XAI, confidence, drift, or model evaluation. Excludes direct ERP/POS ingestion and LLM-generated quantities.
color: "#FB8C00"
tags:
  - skill
  - role/forecasting-ml-engineer
  - domain/forecasting
  - domain/xai
---

# Hybrid Forecast and XAI

## Product boundary

Treat the BI forecast as a governed quantitative input, not unquestioned truth. Combine it with TanitHub-owned store context and normalized external signals through deterministic transformations or trained models. Use the LLM only to contextualize verified results and qualitative evidence.

Do not require direct ERP or POS ingestion. Do not fabricate a numerical fallback when evidence is missing.

## Required forecast contract

Require tenant, store, SKU or category, forecast horizon, generated time, data cutoff, model version, point or quantile forecasts, calibration or confidence metadata, cold-start flag, currency or unit semantics, and feature-family disclosure.

Reject or quarantine records with ambiguous grain, missing units, future data cutoffs, incompatible horizons, cross-tenant identifiers, or expired provenance.

## Fusion workflow

1. Validate the BI result and platform-signal provenance.
2. Detect whether BI already used weather, seasonality, promotions, trends, or other external feature families.
3. Build platform features from store profile, platform behavior, local patterns, preferences, constraints, and external signals.
4. Prevent double counting by excluding, residualizing, or explicitly modeling overlapping evidence.
5. Produce the deterministic hybrid result, uncertainty interval, confidence tier, and contribution ledger.
6. Generate local and global attribution artifacts when the selected model supports them.
7. Route cold-start, stale, conflicting, or low-confidence results to explicit review or insufficient-evidence states.
8. Provide the LLM only typed facts, attribution values, anomaly flags, and evidence citations.

## Explainability contract

Every result must distinguish the BI baseline, platform adjustment, final hybrid result, uncertainty, important drivers, opposing drivers, anomaly flags, freshness, cold-start state, and known limitations. Attribution values must preserve their original units, baseline, direction, and model version.

SHAP is a proposed attribution framework for compatible platform models. Evidently is a proposed evaluation and drift framework. Read [the open-source foundation registry](../../references/open-source-foundations.md) when selecting or evaluating these tools.

## Evaluation

Evaluate the BI baseline and hybrid result separately. Compare calibration, coverage, bias, weighted error, alert usefulness, and store or category cohorts. Never claim improvement from synthetic data alone. When labels are unavailable, report proxy and stability metrics as such.

## Invariants

- Numerical forecasts, confidence intervals, feature attribution values, and adjustments execute outside the LLM.
- Store preferences are context or constraints, not observed demand.
- `COLD_START`, `STALE`, `CONFLICTING_EVIDENCE`, and `INSUFFICIENT_EVIDENCE` are visible states.
- Forecast artifacts remain tenant-scoped and auditable.

## Handoffs

- [Agentic AI Engineer](../../profiles/agentic_ai_engineer.md) receives typed evidence for explanations.
- [Product Analytics and UX Engineer](../../profiles/product_analytics_ux_engineer.md) presents uncertainty and drivers.
- [Alert Automation Engineer](../../profiles/alert_automation_engineer.md) consumes governed anomaly and risk events.
- [QA Lead](../../profiles/qa_lead.md) verifies numerical, cohort, attribution, and consistency behavior.
