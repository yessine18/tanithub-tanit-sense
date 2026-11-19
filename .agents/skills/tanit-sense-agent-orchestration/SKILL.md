---
name: tanit-sense-agent-orchestration
description: LangGraph orchestration for BI-result validation, platform-signal fusion, XAI evidence, bounded LLM reasoning, alerts, and AI-assisted carts. Use when designing agents, graph nodes, tool contracts, fallbacks, or human-approval routing.
color: "#00ACC1"
tags:
  - skill
  - role/agentic-ai-engineer
  - domain/orchestration
---

# Tanit-Sense Agent Orchestration Skill

<span style="display:inline-block; background-color:#00ACC1; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/agentic-ai-engineer</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/orchestration</span>

## 1. Description & Purpose
Guides the design and execution of agentic workflows in Tanit-Sense using LangGraph. Enforces a strict demarcation between deterministic computational nodes and generative reasoning nodes.

## 2. Activation Conditions
Activate this skill whenever:
- Defining or refactoring the LangGraph state machine (`agents/orchestrator.py`).
- Creating agent tool interfaces (read-only vs. write-capable).
- Setting up conditional routing edges, retry policies, or timeout handling.
- Structuring LLM context prompts and enforcing Pydantic structured outputs.

## 3. Prerequisites
- `phase_3_system_architecture_security_mlops_spec.md` Section 3.
- Familiarity with LangGraph state graphs, nodes, and conditional edges.

## 4. Instructions & Procedures
1. **Node Demarcation:**
   - **Deterministic Nodes (Python):**
     * `node_contract_check`: Validates BI result, platform signals, tenant scope, provenance, and freshness.
     * `node_hybrid_fusion`: Executes approved deterministic BI and platform-signal fusion.
     * `node_xai`: Produces attribution, uncertainty, anomaly, cold-start, and limitation artifacts.
     * `node_constraint_solver`: Applies inventory, MOQ, pack, budget, price, and delivery constraints.
     * `node_alert_policy`: Prioritizes, groups, deduplicates, or suppresses business alerts.
     * `node_cart_prepare`: Creates an auditable proposed cart without purchasing authority.
     * `node_b2b_po_submit`: Dispatches an idempotent draft PO only after verified approval.
   - **Agentic Nodes (DGX Spark LLM):**
     * `node_context_reasoning`: Contextualizes verified evidence and drafts plain-language explanations without recalculating numbers.
2. **Strict Tool Contracts:**
   - Read-only tools: `get_bi_forecast()`, `get_store_profile()`, `get_platform_signals()`, `get_external_evidence()`, `get_supplier_terms()`.
   - Write-capable tools: `emit_alert()`, `prepare_cart()`, `stage_draft_po()` after approval.
   - All tools must accept typed Pydantic arguments, enforce tenant isolation, and record audit events.
3. **Resilience & Fallback:**
   - If the DGX Spark LLM endpoint times out ($> 5000\text{ms}$) or fails, the graph routes to `node_template_narrative`, emitting a deterministic, rule-based text explanation. The restock recommendation is NEVER dropped due to LLM failure.

## 5. Standard Workflow
1. Initialize `RestockState` with verified `tenant_id` and candidate `sku_bcu`.
2. Validate BI, platform, store, and external evidence contracts.
3. Execute deterministic hybrid fusion, XAI, and constraint nodes.
4. Route insufficient, stale, cold-start, or conflicting evidence explicitly.
5. Invoke DGX reasoning only with typed verified facts and evidence references.
6. Prioritize alerts and emit an explainable proposed cart to human approval.

## 6. Constraints & Invariants
- **INVARIANT:** Agents do not possess autonomous authority to submit purchase orders without human validation.
- **INVARIANT:** LLMs do not execute mathematical calculations, create attribution values, evaluate permissions, prioritize alerts numerically, or validate cart constraints.
- **INVARIANT:** Missing BI output never authorizes an LLM-generated numerical forecast.

## 7. Permissions & Authority Boundaries
- LangGraph runs within the authenticated tenant context established by API middleware.

## 8. Expected Outputs & Artifacts
- LangGraph workflow definition (`agents/orchestrator.py`).
- Tool contracts (`agents/tools.py`).
- LangSmith tracing integration.

## 9. Validation Checklist
- [ ] Are all numerical values pre-calculated by deterministic nodes before LLM invocation?
- [ ] Does the graph fall back gracefully to template text if DGX Spark is unreachable?
- [ ] Is human validation required before the B2B PO submission node can execute?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Agentic AI Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Agentic AI & Orchestration Engineer](../../profiles/agentic_ai_engineer.md) — Primary owner and implementer of the LangGraph state machine and tool contracts.

## 12. Related Skills
- [tanit-sense-human-approval](../tanit-sense-human-approval/SKILL.md) — Omnichannel restock card generation and HITL approval state machine.
- [tanit-sense-project-context](../tanit-sense-project-context/SKILL.md) — Invariants (INV-01/INV-02), 9-step decision model, hardware topology.
- [tanit-sense-hybrid-forecast-xai](../tanit-sense-hybrid-forecast-xai/SKILL.md) — BI-result fusion, platform ML, XAI, uncertainty, and cold-start evidence.
- [tanit-sense-alert-automation](../tanit-sense-alert-automation/SKILL.md) — Alert lifecycle and fatigue controls.
- [tanit-sense-ai-cart-analytics-ux](../tanit-sense-ai-cart-analytics-ux/SKILL.md) — Store-manager evidence and cart experience.
