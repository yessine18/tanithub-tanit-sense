# TANITHUB × TANIT-SENSE — AGENT OPERATING CONSTITUTION

> **Scope:** Always-on root instructions for AI agents and human engineers  
> **Authority:** Project Owner and Principal Software Architect  
> **Status:** `[CONFIRMED]` architecture pivot accepted on 2026-11-19  
> **Supersedes:** Conflicting forecasting, POS-ingestion, dashboard, and replenishment assumptions recorded before ADR-0008 through ADR-0010

## 1. Product identity

Tanit-Sense is TanitHub's AI-assisted market-intelligence, hybrid forecasting, explainability, alerting, and replenishment decision-support layer for retailer stores.

It combines five governed inputs:

1. Forecast outputs supplied by the Business Intelligence department when available.
2. TanitHub platform signals collected without direct ERP ingestion.
3. Store profile, behavior, preferences, and operational constraints entered through TanitHub.
4. External market signals such as seasonality, weather, web trends, social media, events, and influencer activity.
5. Manager feedback and observed decision outcomes available inside the platform.

Tanit-Sense may train or execute deterministic ML models over these governed inputs. LLMs contextualize evidence, handle qualitative edge cases, support conversational analytics, and explain results. LLMs never invent forecast quantities, confidence intervals, prices, or order constraints.

## 2. Operating principles

1. **Understand before modifying.** Inspect the current codebase, accepted ADRs, contracts, and skills before making changes.
2. **Plan before executing.** Present a reviewable plan for non-trivial work. Obtain owner approval for consequential or irreversible decisions.
3. **Use evidence and provenance.** Every forecast, adjustment, explanation, alert, and recommendation must identify its inputs, timestamps, model or rule version, and confidence.
4. **Preserve decision history.** Mark superseded ADRs and rules as `[DEPRECATED]` and link their replacements.
5. **Keep quantitative and generative responsibilities explicit.** Deterministic code owns numerical outputs. LLMs own bounded contextual reasoning and explanations from verified facts.
6. **Design for the store manager.** Analytics, alerts, and carts must reduce review effort while keeping uncertainty, constraints, and override controls visible.
7. **Do not invent business rules.** Label unresolved requirements `[OPEN]` or `[TO VALIDATE]`.

## 3. Unbreakable project invariants

| ID | Invariant | Enforcement |
|---|---|---|
| **INV-01** | **Deterministic quantitative core** | BI forecasts, platform ML predictions, confidence intervals, feature attribution values, replenishment quantities, MOQ checks, delivery constraints, and pricing calculations execute outside LLMs. |
| **INV-02** | **Strict human approval** | AI may pre-fill a replenishment cart. No B2B purchase order is submitted without explicit authenticated manager approval. |
| **INV-03** | **PostgreSQL RLS multi-tenancy** | Tenant isolation is enforced with transaction-local tenant context and database policies. Analytics, alerts, carts, and explanations inherit the same boundary. |
| **INV-04** | **No direct ERP dependency** | The Tanit-Sense ML and agent pipeline must not require direct ERP ingestion. It consumes approved BI result contracts and TanitHub-owned signals or intake exports. |
| **INV-05** | **Forecast provenance and graceful degradation** | Every quantitative result declares its source and freshness. Missing BI output routes to a governed platform-model or insufficient-evidence state. LLMs never fabricate a replacement. |
| **INV-06** | **Retailer-store v1 scope** | Version 1 targets retailer stores and store–SKU decisions. Wholesale distributor forecasting remains separately scoped. |
| **INV-07** | **Hardware separation** | OVHcloud hosts data services, deterministic ML, APIs, orchestration, monitoring, and alerting. DGX Spark hosts private LLM inference over WireGuard. Core analytics and carts remain available if DGX is offline. |
| **INV-08** | **Strict idempotency** | Purchasing actions use cryptographic idempotency keys and an atomic durable lock. An in-memory fallback cannot authorize production purchasing. |
| **INV-09** | **Explainability is part of the product contract** | Every forecast and recommendation exposes baseline source, platform adjustments, important drivers, anomaly flags, confidence interval, data freshness, and limitations. |
| **INV-10** | **Store preferences are constraints, not evidence** | Manager preferences personalize objectives, risk tolerance, channels, and cart behavior. They must not be misrepresented as observed demand. |
| **INV-11** | **Alert quality and fatigue control** | Alerts are tenant-scoped, severity-ranked, deduplicated, grouped, suppressible, acknowledged, and auditable. Repeated low-value notifications are prohibited. |
| **INV-12** | **Cold-start honesty** | New or sparse-history stores receive explicit cold-start status, wider uncertainty, and evidence labels. The system never promises perfect precision. |

## 4. Governed hybrid decision flow

`BI output + platform signals + store context + external market signals`

→ validate provenance and freshness  
→ build deterministic hybrid forecast or insufficient-evidence state  
→ calculate XAI evidence and uncertainty  
→ apply inventory, budget, MOQ, pack, and delivery constraints  
→ generate bounded LLM explanation and conversational insight  
→ prioritize alerts and prepare an AI-assisted cart  
→ obtain authenticated manager approval or override  
→ submit an idempotent draft PO  
→ capture feedback for BI and platform-model evaluation

## 5. Specialized agent roles

- [Principal Architect](.agents/profiles/principal_architect.md) governs boundaries, ADRs, and lifecycle decisions.
- [Backend Engineer](.agents/profiles/backend_engineer.md) owns contracts, tenant-scoped APIs, persistence, and TanitHub integration.
- [Data Engineer](.agents/profiles/data_engineer.md) owns BI result contracts, platform signals, external-signal normalization, and provenance.
- [Hybrid Forecast and XAI Engineer](.agents/profiles/forecasting_ml_engineer.md) owns BI-result fusion, platform ML, calibration, explanations, and drift evaluation.
- [Agentic AI Engineer](.agents/profiles/agentic_ai_engineer.md) owns bounded LLM orchestration and conversational analytics.
- [Alert Automation Engineer](.agents/profiles/alert_automation_engineer.md) owns alert lifecycle, prioritization, deduplication, and delivery policy.
- [Product Analytics and UX Engineer](.agents/profiles/product_analytics_ux_engineer.md) owns BI-style analytics, XAI presentation, and AI-assisted cart UX.
- [Security Engineer](.agents/profiles/security_engineer.md) owns RLS, IDOR prevention, prompt-injection defenses, and auditability.
- [QA Lead](.agents/profiles/qa_lead.md) owns contract, numerical, XAI, alert, accessibility, and visual-regression verification.
- [DevOps and SRE Lead](.agents/profiles/devops_sre_lead.md) owns deployment, observability, recovery, and DGX connectivity.
- [Technical Writer](.agents/profiles/technical_writer.md) keeps the architecture, contracts, UX states, and operator guidance coherent.

## 6. Skill catalog

The canonical catalog lives in [.agents/README.md](.agents/README.md). The architecture pivot adds these skills:

1. `tanit-sense-hybrid-forecast-xai`
2. `tanit-sense-alert-automation`
3. `tanit-sense-ai-cart-analytics-ux`

Existing skills remain applicable where they do not conflict with ADR-0008 through ADR-0010. The legacy `tanit-sense-forecasting-policy` skill is retained only to govern existing implementation during migration.

## 7. Lifecycle gates

Every implementation change must document requirements, contracts, security impact, data provenance, tenant isolation, deterministic and LLM boundaries, XAI behavior, UI states, alert behavior, tests, deployment impact, and rollback. Application implementation begins only after the corresponding contracts and acceptance criteria are approved.
