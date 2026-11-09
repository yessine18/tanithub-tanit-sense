---
name: tanit-sense-agent-orchestration
description: LangGraph state machine design, node definitions, conditional edges, error recovery, and tool contracts for Tanit-Sense agentic workflows. Activate when designing agents, LangGraph nodes, or LLM tools.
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
     * `node_ingest_check`: Validates data freshness and flags.
     * `node_product_selection`: Filters active candidate SKUs using the Syntetos-Boylan funnel.
     * `node_forecast_solver`: Executes statistical forecasting and replenishment math ($ROP, SS, MOQ, C1\text{-}C5$).
     * `node_policy_gate`: Validates store budget caps and confidence thresholds ($\ge 60\%$).
     * `node_b2b_po_submit`: Dispatches idempotent purchase orders upon verified approval.
   - **Agentic Nodes (DGX Spark LLM):**
     * `node_context_reasoning`: Formulates explainable narratives and driver attribution based strictly on pre-computed numbers.
2. **Strict Tool Contracts:**
   - Read-only tools: `get_store_inventory()`, `get_supplier_terms()`, `get_forecast_history()`.
   - Write-capable tools: `stage_draft_po()`, `emit_restock_card()`.
   - All tools must accept typed Pydantic arguments, enforce tenant isolation, and record audit events.
3. **Resilience & Fallback:**
   - If the DGX Spark LLM endpoint times out ($> 5000\text{ms}$) or fails, the graph routes to `node_template_narrative`, emitting a deterministic, rule-based text explanation. The restock recommendation is NEVER dropped due to LLM failure.

## 5. Standard Workflow
1. Initialize `RestockState` with verified `tenant_id` and candidate `sku_bcu`.
2. Execute deterministic selection, forecasting, and replenishment solver nodes.
3. If restock deficit exists, invoke context reasoning node (DGX Spark).
4. Run policy validation gate; if confidence $< 60\%$, abstain and log to review queue.
5. Emit explainable restock card to human approval stage.

## 6. Constraints & Invariants
- **INVARIANT:** Agents do not possess autonomous authority to submit purchase orders without human validation.
- **INVARIANT:** LLMs do not execute mathematical calculations or evaluate user permissions.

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
- [tanit-sense-forecasting-policy](../tanit-sense-forecasting-policy/SKILL.md) — Pre-computed statistical demand forecasts feeding agent reasoning nodes.
