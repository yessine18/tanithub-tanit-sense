---
tags: [ads/architecture, ads/tools]
cssclasses: [ads-note, ads-indigo]
status: CONFIRMED
---

# Agent-Tool Mapping

Every capability has one canonical note. Links below are valid Obsidian wikilinks and form the colored graph edges.

| Agent | Canonical tools and services |
|---|---|
| [[Global Orchestrator Agent]] | [[Store Agent Context Builder]], [[Contract & Provenance Validation]], [[Cold-Start & Evidence Routing]], [[Alert Qualification & Lifecycle]], [[Provenance Audit & Observability]] |
| [[Store Decision Agent Template]] | [[Store Agent Context Builder]], [[Store Profile & Platform Signals]], [[Contract & Provenance Validation]], [[Provenance Audit & Observability]] |
| [[Evidence Intake Agent]] | [[BI Forecast Result Intake]], [[Store Profile & Platform Signals]], [[External Market Evidence]], [[Manager Feedback Capture]], [[Contract & Provenance Validation]] |
| [[Market Intelligence Agent]] | [[External Market Evidence]], [[Market Feature Qualification]], [[Contract & Provenance Validation]] |
| [[Cross-Store Intelligence Agent]] | [[Peer Store Benchmarking]], [[Contract & Provenance Validation]], [[Cold-Start & Evidence Routing]], [[Provenance Audit & Observability]] |
| [[Hybrid Forecast & XAI Agent]] | [[Hybrid Forecast Fusion]], [[XAI & Uncertainty]], [[Cold-Start & Evidence Routing]], [[Operational Constraint Solver]] |
| [[Explanation & Conversational Analytics Agent]] | [[Bounded LLM Explanation]], [[Analytics Semantic Layer]], [[XAI & Uncertainty]] |
| [[Alert Automation Agent]] | [[Alert Qualification & Lifecycle]], [[AI Cart Preparation]], [[Provenance Audit & Observability]] |
| [[AI Cart & Approval Agent]] | [[Operational Constraint Solver]], [[AI Cart Preparation]], [[Authenticated Approval & Draft PO]], [[Manager Feedback Capture]] |

## Permission classes
- **Read-only evidence:** BI results, store profile, platform signals, external evidence, supplier terms.
- **Deterministic computation:** fusion, XAI, constraints, alert scoring, cart calculations.
- **Bounded generation:** explanation and conversational text from typed evidence.
- **Write-capable:** alert persistence, draft-cart persistence, feedback capture.
- **Protected financial boundary:** draft PO staging only after authenticated approval and revalidation.

## Store-instance rule

One shared [[Store Decision Agent Template]] is instantiated logically for the authenticated store. Its context is loaded from governed store-profile fields for each workflow. The orchestrator never copies code or creates unrestricted long-term LLM memory per store.

Cross-store insights are supplied only through [[Peer Store Benchmarking]] using approved aggregates or anonymized cohorts. Raw cross-tenant access remains prohibited.
