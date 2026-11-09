---
name: tanithub-integration
description: Guides the technical integration between Tanit-Sense, b2b.tanithub.com, and ZenLogistiques WMS. Enforces idempotent draft Purchase Order creation, inventory query contracts, and failure recovery.
color: "#1E88E5"
tags:
  - skill
  - role/backend-engineer
  - domain/integration
---

# TanitHub Integration Skill

<span style="display:inline-block; background-color:#1E88E5; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/backend-engineer</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/integration</span>

## 1. Description & Purpose
Governs all network communication, API client contracts, and synchronization flows between Tanit-Sense and the authoritative TanitHub B2B marketplace (`b2b.tanithub.com`) and logistics system (ZenLogistiques).

## 2. Activation Conditions
Activate this skill whenever:
- Implementing or modifying the `b2b_client.py` or ZenLogistiques client adapters.
- Generating draft B2B Purchase Orders (*Bon de Commande*).
- Handling network timeouts, retries, and idempotency guarantees for purchasing actions.
- Synchronizing delivery actuals and carrier performance metrics.

## 3. Prerequisites
- `phase_3_system_architecture_security_mlops_spec.md` Stage 19–21.
- Redis client configuration for atomic SHA-256 idempotency locks.

## 4. Instructions & Procedures
1. **Strict Idempotency:**
   - Every PO submission to `b2b.tanithub.com` must include a cryptographic idempotency key:
     $$\text{Key} = \text{SHA-256}(\text{store\_id} + \text{sku\_bcu} + \text{approved\_qty} + \text{recommendation\_id} + \text{batch\_date})$$
   - Acquire a 24-hour lock in Redis with `SETNX` before dispatching the HTTP request.
2. **Upstream Stock & Price Verification:**
   - Before submitting a draft PO, query `b2b.tanithub.com` to confirm that distributor stock is still available and that the C1–C5 wholesale price has not increased.
   - If price increased by $> 0\%$, hold the order and alert the merchant for re-confirmation.
3. **Draft State Staging:**
   - Always submit purchase orders in `DRAFT_PENDING_DISTRIBUTOR` state. Never submit binding irrevocable bank debits directly.

## 5. Standard Workflow
1. Verify merchant approval token and recommendation status (`APPROVED`).
2. Generate SHA-256 idempotency key and acquire Redis lock.
3. Perform pre-flight stock and price check against B2B catalog.
4. Execute authenticated POST to `/api/v1/b2b/purchase-orders`.
5. Record returned official reference (e.g., `PO-TN-2026-08492`) in the audit log.

## 6. Constraints & Invariants
- **INVARIANT:** Zero duplicate purchase orders. Retries must use the identical idempotency key.
- **INVARIANT:** No order submission without authenticated human approval.

## 7. Permissions & Authority Boundaries
- Client utilizes store-scoped service credentials.
- Inability to acquire Redis lock halts order dispatch immediately.

## 8. Expected Outputs & Artifacts
- Robust B2B API client (`infrastructure/b2b_client.py`).
- Idempotency test suite and network failure simulation tests.

## 9. Validation Checklist
- [ ] Does a simulated network retry produce exactly one B2B purchase order?
- [ ] Is the Redis idempotency lock acquired atomically?
- [ ] Is the order aborted if upstream stock has dropped to zero?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Backend Integration Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Backend & API Engineer](../../profiles/backend_engineer.md) — Implementation of HTTP clients, Redis idempotency locks (`SETNX`), and B2B draft PO submission.

## 12. Related Skills
- [tanit-sense-human-approval](../tanit-sense-human-approval/SKILL.md) — Omnichannel restock card triggers leading to draft PO dispatch.
- [tanithub-domain-knowledge](../tanithub-domain-knowledge/SKILL.md) — Commercial workflows, ZenLogistiques WaaS fulfillment, and C1–C5 pricing coefficients.
