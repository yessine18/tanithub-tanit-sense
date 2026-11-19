# ADR-0003: Two-Level Forecasting Ensemble (Meta-Prophet + XGBoost Residuals)

## Status
**DEPRECATED** [DEPRECATED]

Superseded by [ADR-0008](0008-decoupled-hybrid-forecasting-inputs.md). The Prophet, XGBoost, and Croston implementation was archived and removed during the approved 2026-11-19 cleanup. The current product contract uses governed BI outputs plus TanitHub platform and external signals through a deterministic hybrid model boundary.

## Context
Retail demand exhibits macroscopic trend, weekly seasonality, statutory holiday shifts, and sensitivity to external environmental drivers (temperature shocks, payday cycles, influencer campaigns). Monolithic neural networks require excessive compute and data history, while pure linear models fail to capture non-linear external interactions.

## Decision
For smooth and erratic time series, we implement a **Two-Level Hybrid Forecasting Ensemble**:
- **Level 1 (Meta-Prophet):** Decomposes time series into baseline trend, day-of-week seasonality, and statutory calendar holidays.
- **Level 2 (XGBoost Residual Corrector):** Regresses external non-linear signals (weather, payday surge, social trends) on the residuals ($y(t) - \hat{y}_{\text{prophet}}(t)$).
- **Intermittent Series:** Routed separately to Croston / Syntetos-Boylan Approximation (SBA).

## Consequences
### Positive
- Combines the structural stability of additive decomposition with the non-linear feature handling of gradient-boosted trees.
- Exceptional interpretability (SHAP feature attribution).
- Fast training and inference on standard CPU hardware.
### Negative / Trade-offs
- Requires maintaining two separate modeling stages.
