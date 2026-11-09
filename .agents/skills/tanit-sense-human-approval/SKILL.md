---
name: tanit-sense-human-approval
description: Procedures and state machines for Human-in-the-Loop (HITL) approval gates, omnichannel restock card delivery, manager feedback capture, and audit trails. Activate when handling approval workflows or merchant notifications.
color: "#00ACC1"
tags:
  - skill
  - role/agentic-ai-engineer
  - role/backend-engineer
  - domain/orchestration
---

# Tanit-Sense Human Approval & HITL Skill

<span style="display:inline-block; background-color:#00ACC1; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/agentic-ai-engineer</span> <span style="display:inline-block; background-color:#1E88E5; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/backend-engineer</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/orchestration</span>

## 1. Description & Purpose
Governs the Human-in-the-Loop (HITL) approval subsystem. Enforces that no financial commitment or B2B purchase order is created without explicit, authenticated validation from an authorized store purchasing manager.

## 2. Activation Conditions
Activate this skill whenever:
- Generating or rendering restock recommendation cards for Dashboard, WhatsApp, Telegram, or Slack.
- Implementing the approval webhook receiver and merchant action state machine.
- Capturing rejection reason codes and manager quantity adjustments.
- Maintaining the append-only cryptographic audit trail.

## 3. Prerequisites
- `phase_2_domain_data_forecasting_spec.md` Section 5.2.
- Understanding of omnichannel communication security (HMAC signature verification).

## 4. Instructions & Procedures
1. **The 4 Restock Card Actions:**
   - **[Approve (1-Click)]**: Transitions state from `PENDING_APPROVAL` to `APPROVED`. Triggers idempotent draft PO creation on `b2b.tanithub.com`.
   - **[Edit Quantity]**: Opens an inline prompt allowing the manager to adjust quantity. Must enforce carton pack multiples ($\text{PCB}$) and check against monthly budget caps.
   - **[Reject]**: Transitions state to `REJECTED`. Mandates a feedback code:
     * `CASH_FLOW_TIGHT`
     * `SUPPLIER_QUALITY_ISSUE`
     * `MANUAL_RESTOCK_ALREADY_PLACED`
     * `OVERSTOCK_RISK`
     * `OTHER`
   - **[Snooze 48h]**: Defer evaluation for 48 hours; suppress repeated alerts.
2. **Omnichannel Security:**
   - WhatsApp and Telegram interactive button callbacks must verify platform HMAC signatures.
   - The user must possess the `TENANT_PURCHASER` or `TENANT_ADMIN` role.
3. **Cryptographic Audit Log:**
   - Record every approval, edit, rejection, and order creation in an immutable, append-only PostgreSQL table:
     $$\text{Audit Record} = \{\text{timestamp}, \text{user\_id}, \text{tenant\_id}, \text{recommendation\_id}, \text{action}, \text{sha256\_payload}\}$$

## 5. Standard Workflow
1. Dispatch formatted restock card to authorized merchant channel.
2. Receive interactive callback event via webhook.
3. Verify signature and authenticated tenant permissions.
4. Execute state transition atomically; if approved, invoke `b2b_client.py`.
5. Write immutable audit record.

## 6. Constraints & Invariants
- **INVARIANT:** ZERO automated purchase orders without authenticated human validation.
- **INVARIANT:** Audit records cannot be deleted or modified by any platform actor.

## 7. Permissions & Authority Boundaries
- Can only commit orders when presented with an authenticated human approval token.

## 8. Expected Outputs & Artifacts
- HITL webhook receiver (`api/v1/approval.py`).
- Card rendering templates (`infrastructure/notifications/cards.py`).
- Cryptographic audit logger (`infrastructure/audit.py`).

## 9. Validation Checklist
- [ ] Are unauthorized approval clicks rejected with HTTP 403?
- [ ] Does quantity editing enforce supplier carton pack size multiples (PCB)?
- [ ] Is an immutable audit event recorded for every approval or rejection?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Solution Architect & Retail Ops Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Agentic AI & Orchestration Engineer](../../profiles/agentic_ai_engineer.md) — Generates grounded, explainable restock cards with driver attribution and pre-computed numbers.
- [Backend & API Engineer](../../profiles/backend_engineer.md) — Omnichannel webhook endpoints, manager feedback state machine, and audit trail persistence.

## 12. Related Skills
- [tanit-sense-agent-orchestration](../tanit-sense-agent-orchestration/SKILL.md) — LangGraph state graph routing from analysis to restock card emission.
- [tanithub-integration](../tanithub-integration/SKILL.md) — Idempotent draft purchase order submission upon explicit manager approval.
