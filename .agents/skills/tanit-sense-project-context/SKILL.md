---
name: tanit-sense-project-context
description: Current identity and architecture boundaries for Tanit-Sense after the 2026-11-19 pivot. Use for onboarding, architecture alignment, BI-result integration, market intelligence, XAI, alerts, store-manager analytics, and OVHcloud/DGX boundaries.
color: "#7E57C2"
tags:
  - skill
  - role/principal-architect
  - role/forecasting-ml-engineer
  - role/agentic-ai-engineer
  - role/technical-writer
  - domain/architecture
---

# Tanit-Sense Project Context Skill

<span style="display:inline-block; background-color:#7E57C2; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/principal-architect</span> <span style="display:inline-block; background-color:#FB8C00; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/forecasting-ml-engineer</span> <span style="display:inline-block; background-color:#00ACC1; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/agentic-ai-engineer</span> <span style="display:inline-block; background-color:#D81B60; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/technical-writer</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/architecture</span>

## 1. Description & Purpose
Provides the current architecture context after ADR-0008 through ADR-0010. Tanit-Sense combines governed BI forecast results, TanitHub platform signals, store context, and external market intelligence without requiring direct ERP or POS ingestion.

## 2. Activation Conditions
Activate this skill whenever:
- Starting a new coding or design session.
- Evaluating architectural proposals or technology trade-offs.
- Aligning new features with the master project constitution.
- Explaining the relationship between BI outputs, TanitHub signals, OVHcloud, and DGX Spark.

## 3. Prerequisites
- Reading `Tanit-Sense_TanitHub_Master_Project_Constitution_and_Agent_Setup.md`.
- Understanding that Tanit-Sense is a closed-loop decision system, not a generic chatbot.

## 4. Instructions & Procedures
1. **Understand the Pivoted Closed Loop:**
   Receive BI result and platform evidence $\rightarrow$ validate provenance $\rightarrow$ fuse store and market signals deterministically $\rightarrow$ calculate XAI and uncertainty $\rightarrow$ validate operational constraints $\rightarrow$ formulate grounded explanation $\rightarrow$ prioritize alerts and prepare cart $\rightarrow$ obtain human approval $\rightarrow$ execute idempotent draft PO $\rightarrow$ learn and calibrate.
2. **Hardware Topology Awareness:**
   - **OVHcloud CPU Server:** Primary host for PostgreSQL, APIs, deterministic hybrid ML, XAI, orchestration, monitoring, and alerting.
   - **NVIDIA DGX Spark:** Dedicated AI compute node for local LLM inference (vLLM) and embeddings via secure WireGuard VPN.
   - **Decoupled Architecture:** Quantitative forecasting and cart constraints execute deterministically and remain available if DGX Spark is unreachable.
3. **Evidence-Driven Engineering:**
   - Differentiate strictly between `[CONFIRMED]`, `[PROPOSED]`, `[TO VALIDATE]`, and `[OPEN]` assertions.
   - Never present an unverified assumption as a confirmed business requirement.

## 5. Standard Workflow
1. Load project context and active ADRs before starting any task.
2. Verify that proposed changes adhere to the modular monolith architecture.
3. Ensure that tests accompany every new domain function or API endpoint.

## 6. Constraints & Invariants
- **INVARIANT:** BI and platform forecast calculations, uncertainty, attribution, and replenishment math run outside LLMs.
- **INVARIANT:** No autonomous purchasing without human approval.
- **INVARIANT:** v1 scope is strictly Retailer Magasins (50–200 stores).
- **INVARIANT:** No direct ERP or POS dependency in the Tanit-Sense ML and agent pipeline.
- **INVARIANT:** XAI evidence, cold-start status, freshness, and limitations are visible to the store manager.

## 7. Permissions & Authority Boundaries
- Read-only orientation and architectural alignment authority.

## 8. Expected Outputs & Artifacts
- Architecture Decision Records (ADRs).
- Coherent, context-aware code implementations.

## 9. Validation Checklist
- [ ] Does the proposed solution respect the OVHcloud / DGX Spark separation?
- [ ] Are all statistical computations kept outside the LLM?
- [ ] Is human validation preserved before purchasing actions?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Principal Software Architect
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Principal Software Architect & CTO Technical Lead](../../profiles/principal_architect.md) — Architectural invariants (INV-01 to INV-08) enforcement and hardware topology governance.
- [Forecasting & Machine Learning Engineer](../../profiles/forecasting_ml_engineer.md) — Statistical core outside LLMs constraint and closed-loop demand sensing.
- [Agentic AI & Orchestration Engineer](../../profiles/agentic_ai_engineer.md) — Dual-server execution model (OVH CPU + DGX Spark via WireGuard).
- [Technical Writer & Governance Reviewer](../../profiles/technical_writer.md) — System constitution alignment and architecture diagrams.

## 12. Related Skills
- [tanit-sense-architecture-governance](../tanit-sense-architecture-governance/SKILL.md) — Source-of-truth precedence hierarchy and ADR lifecycles.
- [tanithub-domain-knowledge](../tanithub-domain-knowledge/SKILL.md) — Commercial platform relationships, wholesale pricing, and ZenLogistiques logistics.
