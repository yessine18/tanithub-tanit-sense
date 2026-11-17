---
name: tanithub-domain-knowledge
description: Understand and enforce TanitHub business entities, commerce workflows, supplier/distributor/retailer boundaries, wholesale pricing structures, G. Flux clearing (+3%), and ZenLogistiques WaaS fulfillment. Activate when working on domain modeling, business rules, or commercial logic.
color: "#7E57C2"
tags:
  - skill
  - role/principal-architect
  - role/data-engineer
  - role/technical-writer
  - domain/commerce
---

# TanitHub Domain Knowledge Skill

<span style="display:inline-block; background-color:#7E57C2; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/principal-architect</span> <span style="display:inline-block; background-color:#00897B; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/data-engineer</span> <span style="display:inline-block; background-color:#D81B60; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/technical-writer</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/commerce</span>

## 1. Description & Purpose
Provides comprehensive, authoritative guidance on the TanitHub commercial ecosystem. Enforces strict domain boundaries between suppliers, distributors, retailers, dropshippers, influencers, commercial delegates, and end customers.

## 2. Activation Conditions
Activate this skill whenever:
- Designing or modifying database entities representing stores, catalogs, inventory, or orders.
- Calculating wholesale landed costs, supplier margins, or retailer profitability.
- Evaluating wholesale volume tier pricing or ZenLogistiques fulfillment options.
- Interfacing with G. Flux financial clearing or platform fee structures.

## 3. Prerequisites
- Reading `phase_2_domain_data_forecasting_spec.md`.
- Understanding the difference between physical Retailers (Magasins) and Wholesale Distributors.

## 4. Instructions & Procedures
1. **Actor Verification:** Always verify the business function and inventory ownership of any platform entity before writing logic.
   - Retailers (Magasins) own stock and sell to consumers.
   - Dropshippers do not own physical stock.
   - Distributors sell wholesale to retailers and dropshippers.
   - Suppliers own master product listings and define wholesale price schedules.
2. **Wholesale Pricing & Volume Tiers:** Model wholesale prices as piecewise step-functions. Never assume linear discounts. Always verify supplier pack sizes (PCB) and Minimum Order Quantities (MOQ).
3. **Financial Deductions:** Every profit or margin assertion must subtract:
   - TanitHub Platform Commission: $+3\%$ (G. Flux).
   - Carrier transport fees: $5\%\text{--}15\%$.
   - Regional COD return loss factor ($15\%\text{--}30\%$).

## 5. Standard Workflow
1. Identify participating actor and tenancy scope.
2. Resolve upstream supplier/distributor commercial terms from `supplier_catalog`.
3. Check ZenLogistiques SLA mode (Delegated, Hybrid 3-day SLA, or Integrated WaaS).
4. Apply G. Flux fee and COD adjustments to determine true net landed margin.

## 6. Constraints & Invariants
- **INVARIANT:** Tanit-Sense is NOT an ERP. It does not create master products or alter bank balances.
- **INVARIANT:** v1 targets Retailer Magasins only. Wholesale distributor demand forecasting is deferred.

## 7. Permissions & Authority Boundaries
- Read-only access to master catalog and wholesale pricing schedules.
- No direct write access to G. Flux ledger accounts.

## 8. Expected Outputs & Artifacts
- Validated domain model classes (`domain/actors.py`, `domain/inventory.py`).
- Commercial feasibility calculations.

## 9. Validation Checklist
- [ ] Are all financial deductions (+3%, logistics, COD) accounted for?
- [ ] Is inventory ownership explicitly respected?
- [ ] Are volume discount price tiers validated against supplier MOQ?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Principal Software Architect
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Principal Software Architect & CTO Technical Lead](../../profiles/principal_architect.md) — System boundaries, business model integrity, and commercial invariant alignment.
- [Data Engineer & Ingestion Lead](../../profiles/data_engineer.md) — Catalog structures, retailer inventory models, and supplier pricing tiers.
- [Technical Writer & Governance Reviewer](../../profiles/technical_writer.md) — Master constitution documentation and business domain models.

## 12. Related Skills
- [tanithub-actor-role-permissions](../tanithub-actor-role-permissions/SKILL.md) — Mapping commercial roles to technical permissions and database RLS.
- [tanithub-integration](../tanithub-integration/SKILL.md) — B2B marketplace API contracts and draft purchase order schemas.
