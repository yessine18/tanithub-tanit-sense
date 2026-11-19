---
name: tanit-sense-forecasting-policy
description: Legacy migration guidance for the pre-pivot POS-based Prophet, XGBoost, and Croston implementation. Use only when auditing, testing, or retiring existing forecasting code. Use tanit-sense-hybrid-forecast-xai for all current architecture work.
color: "#FB8C00"
tags:
  - skill
  - role/forecasting-ml-engineer
  - role/qa-lead
  - domain/forecasting
---

# Tanit-Sense Forecasting Policy Skill

> **Status:** `[DEPRECATED]` for new architecture work as of 2026-11-19. ADR-0008 supersedes the POS-based model ownership described below. Preserve this file to govern migration of existing code. For current forecast contracts, BI fusion, platform ML, cold-start behavior, XAI, or evaluation, use [tanit-sense-hybrid-forecast-xai](../tanit-sense-hybrid-forecast-xai/SKILL.md).

<span style="display:inline-block; background-color:#FB8C00; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/forecasting-ml-engineer</span> <span style="display:inline-block; background-color:#FDD835; color:#000000; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/qa-lead</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/forecasting</span>

## 1. Description & Purpose
Defines the machine learning, statistical modeling, and backtesting policies for Tanit-Sense. Enforces strict mathematical rigor, anti-temporal leakage checks, and quantitative evaluation targets.

## 2. Activation Conditions
Activate this legacy skill only when:
- Auditing or retiring the existing Prophet, XGBoost, EWMA, or Croston/SBA implementation.
- Verifying that migration preserves historical behavior until replacement.
- Comparing legacy outputs with the new BI-result and platform-model contract.
- Maintaining tests for legacy store–SKU routing during the transition.

## 3. Prerequisites
- `phase_2_domain_data_forecasting_spec.md` Section 4.
- Familiarity with Meta Prophet, XGBoost, and the Syntetos-Boylan demand classification framework.

## 4. Instructions & Procedures
1. **Demand Classification Funnel:**
   - Compute $ADI$ (cutoff $1.32$) and $CV^2$ (cutoff $0.49$) over a 90-day window.
   - Smooth ($ADI < 1.32, CV^2 < 0.49$) $\rightarrow$ Prophet + XGBoost.
   - Intermittent ($ADI \ge 1.32, CV^2 < 0.49$) $\rightarrow$ Croston / SBA.
   - Erratic ($ADI < 1.32, CV^2 \ge 0.49$) $\rightarrow$ XGBoost with Huber loss.
   - Lumpy ($ADI \ge 1.32, CV^2 \ge 0.49$) $\rightarrow$ SBA with inflated safety factor or manual review.
2. **Two-Level Ensemble Formulation:**
   - Level 1: Meta-Prophet fits macroscopic trend, day-of-week seasonality, and holidays $\rightarrow \hat{y}_{\text{prophet}}(t)$.
   - Compute residuals: $r(t) = y(t) - \hat{y}_{\text{prophet}}(t)$.
   - Level 2: XGBoost regresses external signals (weather, payday, trends) onto residuals $\rightarrow \hat{r}(t)$.
   - Final forecast: $\hat{d}(t) = \max(0, \hat{y}_{\text{prophet}}(t) + \hat{r}(t))$.
3. **Anti-Leakage Enforcement:**
   - All lag features must strictly reference $t-k$ where $k \ge 1$. Target sales on day $t$ must never leak into feature columns for day $t$.
4. **Evaluation Thresholds:**
   - WMAPE $\le 22\%$ across core catalog.
   - Forecast Bias within $[-2\%, +2\%]$.
   - Tolerance Coverage Rate ($< 10\%$ error) $\ge 85\%$.

## 5. Standard Workflow
1. Ingest clean, de-censored daily demand series $\tilde{d}(t)$.
2. Classify series via Syntetos-Boylan funnel.
3. Construct leak-free feature matrix with historical lags and external signals.
4. Fit baseline models and the two-level ensemble.
5. Execute rolling-origin cross-validation (e.g., 6 folds, 7-day step).
6. Log metrics, parameters, and model artifacts to MLflow.

## 6. Constraints & Invariants
- **INVARIANT:** LLMs NEVER compute numerical forecasts.
- **INVARIANT:** Always evaluate on net demand after COD returns: $\hat{d}_{\text{realized}} = \hat{d}_{\text{gross}} \times (1 - R_{\text{COD}})$.

## 7. Permissions & Authority Boundaries
- Full control over ML pipelines and MLflow experiment runs.

## 8. Expected Outputs & Artifacts
- Forecasting modules (`forecasting/ensemble.py`, `forecasting/backtest.py`).
- MLflow logged runs and model metrics.

## 9. Validation Checklist
- [ ] Is temporal leakage strictly prevented across all feature columns?
- [ ] Are intermittent series correctly routed away from Prophet to Croston/SBA?
- [ ] Does the backtesting pipeline report WMAPE, Bias, and RMSE accurately?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** ML & Forecasting Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Forecasting & Machine Learning Engineer](../../profiles/forecasting_ml_engineer.md) — Syntetos-Boylan classifier, Prophet+XGBoost ensemble, and backtesting harnesses.
- [QA & Quality Engineering Lead](../../profiles/qa_lead.md) — Validation of forecasting accuracy benchmarks, WMAPE/Bias thresholds, and numerical test suites.

## 12. Related Skills
- [tanit-sense-stockout-awareness](../tanit-sense-stockout-awareness/SKILL.md) — Input dé-censuration to avoid downward forecast bias on zero-sales stockout days.
- [tanit-sense-project-context](../tanit-sense-project-context/SKILL.md) — Architectural invariants (INV-01: math runs strictly outside LLMs).
- [tanit-sense-agent-orchestration](../tanit-sense-agent-orchestration/SKILL.md) — Integration of forecasts into LangGraph state machine.
