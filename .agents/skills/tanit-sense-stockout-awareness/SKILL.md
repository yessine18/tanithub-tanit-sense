---
name: tanit-sense-stockout-awareness
description: Legacy reference for stockout-censored POS demand handling. Use only when auditing existing decensoring code or validating BI-provided stockout methodology. Tanit-Sense no longer requires POS or direct ERP ingestion under ADR-0008.
color: "#00897B"
tags:
  - skill
  - role/data-engineer
  - role/forecasting-ml-engineer
  - domain/data
---

# Tanit-Sense Stockout Awareness Skill

> **Status:** `[DEPRECATED]` as an owned Tanit-Sense intake responsibility. Preserve for legacy code migration and for reviewing BI methodology when BI supplies stockout-adjusted provenance. Do not introduce POS or direct ERP dependencies.

<span style="display:inline-block; background-color:#00897B; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/data-engineer</span> <span style="display:inline-block; background-color:#FB8C00; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/forecasting-ml-engineer</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/data</span>

## 1. Description & Purpose
Provides technical guidance on handling censored demand. Enforces that sales during out-of-stock periods are never treated as zero demand, preventing downward forecast bias and chronic supply-chain starvation.

## 2. Activation Conditions
Activate this legacy skill only when:
- Auditing the existing decensoring implementation.
- Implementing or testing the latent demand dé-censuration module (`ingestion/decensoring.py`).
- Reviewing BI documentation that claims a forecast uses stockout-adjusted demand.
- Planning removal or isolation of POS-dependent code.

## 3. Prerequisites
- `phase_2_domain_data_forecasting_spec.md` Section 3.4.
- Understanding the difference between truncated/censored observations and true latent demand.

## 4. Instructions & Procedures
1. **Stockout Detection Logic:**
   - On any regular operating day $t$ where store is open, if end-of-day on-hand inventory $I_{\text{on\_hand}}(t) == 0$, flag day $t$ as **CENSORED** (`is_censored = True`).
2. **Latent Demand Imputation:**
   - Do NOT record observed sales $S(t) = 0$ as the training target.
   - For isolated stockout days ($\le 30$ consecutive days), impute latent demand:
     $$\tilde{d}(t) \sim \text{Poisson}(\lambda_{\text{recent}})$$
     Where $\lambda_{\text{recent}}$ is the mean daily sales rate over the last 14 non-stockout operating days.
   - For long-term continuous stockouts ($> 30$ days), mark the SKU as **INACTIVE / LONG-TERM DEPLETED** and prompt merchant confirmation rather than hallucinating infinite unfulfilled demand.
3. **Mid-Day Depletion Extrapolation:**
   - If stock hit zero mid-day and hourly POS timestamps are available, extrapolate full-day latent demand based on the morning sales run-rate.

## 5. Standard Workflow
1. Join daily sales records with corresponding daily inventory snapshots on `(store_id, sku_bcu, date)`.
2. Identify days with $I_{\text{on\_hand}} == 0$ and $S == 0$.
3. Compute rolling non-zero baseline $\lambda_{\text{recent}}$.
4. Substitute zero sales with imputed latent demand $\tilde{d}(t)$ and set `is_censored_imputed = True`.
5. Pass sanitized de-censored series to feature store.

## 6. Constraints & Invariants
- **INVARIANT:** Zero sales during a verified stockout MUST NEVER be fed raw into moving averages or regression targets.
- **INVARIANT:** Imputation must be auditable; raw sales and imputed values must both be preserved.

## 7. Permissions & Authority Boundaries
- Operates within data ingestion and feature engineering pipelines.

## 8. Expected Outputs & Artifacts
- De-censoring transformer (`ingestion/decensoring.py`).
- Unit tests verifying that stockout days do not depress moving average velocity.

## 9. Validation Checklist
- [ ] Are all zero-stock days correctly flagged as censored?
- [ ] Does Poisson imputation restore the expected demand rate?
- [ ] Are long-term depleted SKUs ($> 30$ days) flagged for review?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Data Engineering Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Data Engineer & Ingestion Lead](../../profiles/data_engineer.md) — Implements stockout detection and Poisson latent demand imputation in the intake pipeline.
- [Forecasting & Machine Learning Engineer](../../profiles/forecasting_ml_engineer.md) — Consumes dé-censored demand series to train unbiased time-series models.

## 12. Related Skills
- [tanit-sense-data-quality](../tanit-sense-data-quality/SKILL.md) — Intake manifest validation and historical inventory tracking contracts.
- [tanit-sense-forecasting-policy](../tanit-sense-forecasting-policy/SKILL.md) — Two-level ensemble forecasting trained on reconstructed latent demand.
