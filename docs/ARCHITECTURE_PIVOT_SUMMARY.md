# TanitHub × Tanit-Sense Architecture Pivot Summary

> **Accepted:** 2026-11-19  
> **Scope of this phase:** Governance plus the 2026-11-19 legacy cleanup and contract transition  
> **Application status:** Legacy POS/ERP forecasting code removed; current contracts are scaffolds, not production-complete features

## Product direction

Tanit-Sense becomes the AI-assisted market-intelligence and store-decision layer that combines governed BI forecasts with TanitHub platform signals, store context, operational constraints, and moving external-market evidence.

The quantitative layer owns BI-result validation, platform ML, hybrid fusion, uncertainty, XAI values, anomalies, replenishment math, and cart constraints. The LLM layer owns bounded contextual synthesis, conversational analytics, edge-case explanation, and plain-language insight from verified evidence.

## Target flow

```mermaid
flowchart LR
    BI[BI forecast results] --> V[Contract and provenance validation]
    PI[TanitHub platform signals] --> V
    SP[Store profile and preferences] --> V
    EX[Market and web signals] --> V
    V --> HF[Deterministic hybrid forecast]
    HF --> XA[XAI, uncertainty, anomalies]
    XA --> CS[Constraint solver]
    XA --> AI[Bounded LLM explanation]
    CS --> AL[Alert policy]
    AI --> UX[Interactive analytics]
    AL --> UX
    CS --> CT[AI-assisted cart]
    CT --> HM[Manager review and explicit approval]
    HM --> PO[Idempotent draft PO]
    HM --> FB[Feedback to BI and platform evaluation]
```

## Architecture decisions

- [ADR-0008](adr/0008-decoupled-hybrid-forecasting-inputs.md) removes direct ERP and POS dependency and defines BI-result plus platform-signal fusion.
- [ADR-0009](adr/0009-explainable-ai-assisted-analytics.md) makes XAI and interactive analytics product contracts.
- [ADR-0010](adr/0010-ai-assisted-cart-and-alert-lifecycle.md) defines cart review, manager authority, alert lifecycle, and fatigue controls.
- ADR-0002 and ADR-0003 are deprecated for future architecture work.
- ADR-0001, ADR-0004, ADR-0005, ADR-0006, and ADR-0007 remain active.

## Agent-system changes

- The Forecasting and ML role becomes Hybrid Forecast and XAI Engineer.
- The Agentic AI role coordinates verified evidence, conversational analytics, alerts, carts, and approval while preserving numerical boundaries.
- The Data Engineer owns BI result, platform signal, store profile, external evidence, and provenance contracts.
- Alert Automation Engineer is added.
- Product Analytics and UX Engineer is added.
- Backend, QA, architecture, and documentation roles gain alert, cart, XAI, accessibility, and consistency responsibilities.

## Skill changes

Three new project skills are active.

1. `tanit-sense-hybrid-forecast-xai`
2. `tanit-sense-alert-automation`
3. `tanit-sense-ai-cart-analytics-ux`

The project-context, data-quality, orchestration, human-approval, and role profiles were aligned with the pivot. The previous forecasting and stockout skills are retained as deprecated migration guidance.

## Open-source foundations

The project now records evaluated references for SHAP, Evidently, LangGraph, Apache ECharts, Apache Superset, Carbon Design System, Prometheus Alertmanager, and reusable OpenAI dashboard, visualization, frontend, and visual-testing skills. These are architecture references or proposed frameworks. No new runtime dependency was installed in this phase.

See [.agents/references/open-source-foundations.md](../.agents/references/open-source-foundations.md) for adoption status and selection rules.

## Remaining contracts and acceptance work

The current requirements and BI-alignment baseline is maintained in [Step 1 - Requirements and Decision Baseline](requirements/STEP_01_REQUIREMENTS_AND_DECISION_BASELINE.md). The governed interfaces are documented in [Contract Set v1.0](contracts/CONTRACTS_V1.md), their controlled development fixtures are defined in [Step 3 - Controlled Simulation Scenarios](requirements/STEP_03_CONTROLLED_SIMULATION_SCENARIOS.md), their manager-facing behavior is defined in [Step 4 - Store-Manager UX States](requirements/STEP_04_STORE_MANAGER_UX_STATES.md), structured POC evaluation is defined in [Step 5 - Manager Feedback and UX Acceptance](requirements/STEP_05_MANAGER_FEEDBACK_AND_UX_ACCEPTANCE.md), alert behavior is defined in [Step 6 - Simulated Alert Lifecycle](requirements/STEP_06_SIMULATED_ALERT_LIFECYCLE.md), deterministic BI/platform fusion is defined in [Step 7 - Deterministic Hybrid Decision Slice](requirements/STEP_07_DETERMINISTIC_HYBRID_DECISION_SLICE.md), governed explanations are defined in [Step 8 - Simulated XAI Explanation Layer](requirements/STEP_08_SIMULATED_XAI_EXPLANATION_LAYER.md), manager cart decisions are defined in [Step 9 - Simulated Cart Review and Override](requirements/STEP_09_SIMULATED_CART_REVIEW_AND_OVERRIDE.md), the future BI boundary is defined in [Step 10 - BI Intake and Persistence Contract Slice](requirements/STEP_10_BI_INTAKE_AND_PERSISTENCE_CONTRACT_SLICE.md), moving-market evidence is defined in [Step 11 - External Market Evidence and Decay](requirements/STEP_11_EXTERNAL_MARKET_EVIDENCE_AND_DECAY.md), unlabeled feature evaluation is defined in [Step 12 - Market Features and Proxy Evaluation](requirements/STEP_12_MARKET_FEATURES_AND_PROXY_EVALUATION.md), future real-label comparison is defined in [Step 13 - Outcome Feedback and Evaluation Contract](requirements/STEP_13_OUTCOME_FEEDBACK_AND_EVALUATION_CONTRACT.md), and configurable release-readiness governance is defined in [Step 14 - Evaluation Policy and Release Gates](requirements/STEP_14_EVALUATION_POLICY_AND_RELEASE_GATES.md). Concise completion records are appended to [Implementation Step Summaries](requirements/IMPLEMENTATION_STEP_SUMMARIES.md). Meeting-driven changes are tracked in the [Meeting and Change Register](requirements/MEETING_CHANGE_REGISTER.md).

1. `[TO VALIDATE]` BI delivery SLA, identity mapping, and feature-family disclosure
2. `[TO VALIDATE]` Store-profile and preference field ownership in TanitHub
3. `[TO VALIDATE]` Production hybrid adjustment model and permitted overlap treatments
4. `[OPEN]` Durable alert storage, routing adapters, and escalation rules
5. `[OPEN]` Production cart persistence, stale-price revalidation, and supplier availability checks
6. `[OPEN]` Feedback contract back to BI and platform-model evaluation
7. `[OPEN]` Retention, privacy, and source-licensing rules for external evidence
8. `[OPEN]` Numerical, XAI, alert, accessibility, visual, and security acceptance thresholds
9. `[OPEN]` Real-outcome delivery, cohort coverage, minimum samples, drift, and model-selection policy
