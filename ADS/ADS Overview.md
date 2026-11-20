---
tags:
  - ads/core
  - ads/architecture
cssclasses: [ads-note, ads-core]
status: CONFIRMED
updated: 2026-11-20
---

# ADS Brain — Tanit-Sense Decision Core

> [!abstract] Product identity
> ADS is TanitHub's tenant-safe decision-support brain. It combines governed BI forecast results, TanitHub platform signals, store context, external market evidence, and manager feedback. Deterministic services own all numbers; bounded LLM reasoning explains verified evidence. No direct ERP or POS dependency is required.

## Governed decision loop

```mermaid
flowchart LR
  A[Manager / scheduled request] --> O[Global Orchestrator Agent]
  O --> S[Store Decision Agent instance]
  B[BI + platform + store inputs] --> V[Evidence Intake Agent]
  D[External market evidence] --> M[Market Intelligence Agent]
  S --> V
  S --> M
  S -. cold-start / comparison .-> X[Cross-Store Intelligence Agent]
  V --> F[Hybrid Forecast & XAI Agent]
  M --> F
  X --> F
  F --> E[Explanation & Analytics Agent]
  F --> L[Alert Automation Agent]
  E --> L
  L --> K[AI Cart & Approval Agent]
  K --> H((Store Manager))
  H -- edit / reject / approve --> K
  K -- approved + revalidated --> P[Idempotent draft PO]
  H --> R[Manager feedback]
  R --> V
```

## Navigate the brain

- Runtime agents: [[Global Orchestrator Agent]], [[Store Decision Agent Template]], [[Evidence Intake Agent]], [[Market Intelligence Agent]], [[Cross-Store Intelligence Agent]], [[Hybrid Forecast & XAI Agent]], [[Explanation & Conversational Analytics Agent]], [[Alert Automation Agent]], [[AI Cart & Approval Agent]]
- System flow and boundaries: [[Agent Architecture]]
- Canonical capabilities: [[Agent-Tool Mapping]]
- Color-coded Obsidian navigation: [[Graph View Guide]]

## Agents and their tools

### 1. [[Global Orchestrator Agent]]

**Role:** Runs the full workflow. It checks the request, keeps each store isolated, sends work to the correct agents, and handles failures or missing evidence. It coordinates decisions but does not calculate forecasts or approve orders.

- [[Contract & Provenance Validation]] — checks data structure, tenant, source, freshness, units, and versions.
- [[Cold-Start & Evidence Routing]] — chooses the correct path for new stores, stale data, conflicting evidence, or missing BI results.
- [[Alert Qualification & Lifecycle]] — routes important results into controlled alert states.
- [[Provenance Audit & Observability]] — records inputs, decisions, versions, fallbacks, and failures.

### 2. [[Store Decision Agent Template]]

**Role:** Creates one logical store-scoped agent instance from a shared template. It loads the selected store's profile, preferences, constraints, permissions, and approved context without copying code or creating uncontrolled memory.

- [[Store Agent Context Builder]] — creates the versioned context snapshot for the correct store.
- [[Store Profile & Platform Signals]] — supplies store facts, observed activity, preferences, and constraints.
- [[Contract & Provenance Validation]] — verifies that context belongs to the authenticated tenant/store.
- [[Provenance Audit & Observability]] — records which store context and profile version were used.

### 3. [[Evidence Intake Agent]]

**Role:** Collects all approved inputs and creates one clean evidence package. It rejects or quarantines invalid records and never invents missing information.

- [[BI Forecast Result Intake]] — receives the BI department's forecast, confidence, horizon, version, and included feature families.
- [[Store Profile & Platform Signals]] — loads store characteristics, TanitHub behavior, preferences, and operational constraints.
- [[External Market Evidence]] — receives normalized weather, seasons, events, web trends, social activity, and influencer signals.
- [[Manager Feedback Capture]] — records accepted, edited, rejected, snoozed, and overridden recommendations.
- [[Contract & Provenance Validation]] — validates quality, freshness, tenant ownership, and duplicates.

### 4. [[Market Intelligence Agent]]

**Role:** Finds and qualifies external changes that may affect demand. It decides whether a market signal is relevant to a specific product, place, store, and period.

- [[External Market Evidence]] — provides sourced and time-stamped market observations.
- [[Market Feature Qualification]] — maps signals to stores and products, applies validity and decay, and removes overlaps with BI features.
- [[Contract & Provenance Validation]] — checks whether each signal is reliable and current.
- [[Provenance Audit & Observability]] — preserves the source and reasoning trail.

### 5. [[Cross-Store Intelligence Agent]]

**Role:** Supplies privacy-safe peer-store patterns for cold-start, comparisons, and outlier detection. It uses approved aggregates—not unrestricted raw data from another store.

- [[Peer Store Benchmarking]] — selects comparable cohorts and calculates aggregate ranges and similarity.
- [[Contract & Provenance Validation]] — checks cohort scope, freshness, and privacy rules.
- [[Cold-Start & Evidence Routing]] — decides when peer evidence is useful or insufficient.
- [[Provenance Audit & Observability]] — records cohort definition, sample size, and evidence version.

### 6. [[Hybrid Forecast & XAI Agent]]

**Role:** Produces the final numerical forecast and the evidence behind it. All calculations run through deterministic code or governed ML, never through the LLM.

- [[Hybrid Forecast Fusion]] — combines the BI baseline with approved platform and market signals without double counting.
- [[XAI & Uncertainty]] — calculates confidence intervals, positive and negative drivers, anomalies, freshness, and limitations.
- [[Cold-Start & Evidence Routing]] — handles stores with little history and shows wider uncertainty honestly.
- [[Operational Constraint Solver]] — applies stock, budget, MOQ, pack, supplier, price, and delivery rules.
- [[Provenance Audit & Observability]] — records the model, inputs, adjustments, and final result.

### 7. [[Explanation & Conversational Analytics Agent]]

**Role:** Converts verified results into clear manager explanations and answers dashboard questions using the active filters. It may explain numbers but cannot change them.

- [[Bounded LLM Explanation]] — writes grounded explanations from verified facts on DGX Spark.
- [[XAI & Uncertainty]] — provides the real numerical reasons, confidence, and limitations used in the explanation.
- [[Analytics Semantic Layer]] — keeps charts, filters, exports, and conversational answers consistent.
- [[Provenance Audit & Observability]] — records the evidence given to the LLM and its generated explanation.

### 8. [[Alert Automation Agent]]

**Role:** Turns important risks and opportunities into useful manager alerts. It groups repeated alerts, controls priority, and prevents notification overload.

- [[Alert Qualification & Lifecycle]] — scores, groups, deduplicates, snoozes, acknowledges, resolves, or expires alerts.
- [[AI Cart Preparation]] — creates a proposed replenishment cart when an alert requires action.
- [[Provenance Audit & Observability]] — records alert causes, state changes, delivery, and manager actions.

### 9. [[AI Cart & Approval Agent]]

**Role:** Builds the recommended cart and protects the final human approval step. Managers can edit, reject, snooze, or override recommendations before submission.

- [[Operational Constraint Solver]] — recalculates quantities and checks MOQ, packs, budget, price, availability, and delivery after every edit.
- [[AI Cart Preparation]] — displays products, quantities, confidence, reasons, costs, warnings, and forecast coverage.
- [[Authenticated Approval & Draft PO]] — verifies the manager, revalidates the cart, and creates one idempotent draft PO only after explicit approval.
- [[Manager Feedback Capture]] — saves edits, rejection reasons, and overrides for future evaluation.
- [[Provenance Audit & Observability]] — preserves the complete decision and approval history.

## Non-negotiable boundaries

1. Numerical forecasts, confidence intervals, XAI values, quantities, prices, and constraints are deterministic.
2. LLMs explain verified facts; they never invent or alter numbers.
3. Missing BI results route to an approved platform model or `INSUFFICIENT_EVIDENCE`.
4. Cold-start stores show wider uncertainty and explicit evidence limitations.
5. Alerts are ranked, grouped, deduplicated, suppressible, and auditable.
6. A cart is only a proposal. An authenticated manager must explicitly approve it.
7. PostgreSQL RLS and tenant context protect every artifact and action.

**Architecture authority:** ADR-0008, ADR-0009, ADR-0010 and the root `AGENTS.md` constitution.
