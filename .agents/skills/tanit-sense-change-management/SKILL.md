---
name: tanit-sense-change-management
description: Governs the 11-step change management procedure for requesting, evaluating, approving, and incrementally executing modifications to data contracts, models, APIs, or business logic. Activate when a stakeholder or engineer requests a modification.
color: "#7E57C2"
tags:
  - skill
  - role/principal-architect
  - domain/governance
---

# Tanit-Sense Change Management Skill

<span style="display:inline-block; background-color:#7E57C2; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/principal-architect</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/governance</span>

## 1. Description & Purpose
Provides a disciplined, structured methodology for managing changes to the Tanit-Sense ecosystem. Ensures that changes are evaluated for compatibility, security, testing impact, and operational risk before implementation.

## 2. Activation Conditions
Activate this skill whenever:
- A change is requested by the Project Owner, business stakeholder, or technical lead.
- Modifying a data contract, Pydantic schema, API endpoint, or database table.
- Updating mathematical models, threshold parameters, or agent behavior.
- Retiring or deprecating existing functionality.

## 3. Prerequisites
- `Tanit-Sense_TanitHub_Master_Project_Constitution_and_Agent_Setup.md` Section 0.3 & Section 19.

## 4. Instructions & Procedures
Execute the **11-Step Change Management Procedure** on every non-trivial modification:
1. **Understand Reason:** Identify the precise business, operational, or technical trigger.
2. **Identify Affected Components:** Map all affected modules, database tables, and external interfaces.
3. **Analyse Compatibility:** Determine backward compatibility (breaking vs. non-breaking changes).
4. **Identify Security Implications:** Check for new attack vectors, multi-tenant leakage, or permission bypasses.
5. **Identify Data & Migration Implications:** Plan database migrations (`alembic revision`) and backward rollback scripts.
6. **Identify Affected Tests:** Determine existing tests that must be updated and new test cases required.
7. **Identify Affected Skills & Documentation:** Update relevant `.agents/skills/` and specification documents.
8. **Present Alternatives & Recommendation:** Present options, trade-offs, and estimated effort to the Owner.
9. **Obtain Approval:** Never proceed with breaking or architectural changes without explicit owner sign-off.
10. **Implement Incrementally:** Commit changes in small, reviewable, atomic increments accompanied by passing tests.
11. **Update Architecture & ADRs:** Record the outcome in an ADR and update the master constitution.

## 5. Standard Workflow
```
Change Request -> Impact Analysis -> Security & Test Audit -> Owner Approval -> Incremental Execution -> ADR Update
```

## 6. Constraints & Invariants
- **INVARIANT:** Never silently alter an approved architectural or business invariant.
- **INVARIANT:** Code changes must be accompanied by corresponding test updates in the same commit.

## 7. Permissions & Authority Boundaries
- Prepares change impact analysis and guides execution. Requires owner sign-off for architectural changes.

## 8. Expected Outputs & Artifacts
- Change Proposal & Impact Analysis summaries.
- Atomic Git commits and updated migration scripts.

## 9. Validation Checklist
- [ ] Has an impact analysis been performed across data, security, and tests?
- [ ] Was owner approval obtained for breaking changes?
- [ ] Are rollback procedures documented and tested?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Engineering Governance Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Principal Software Architect & CTO Technical Lead](../../profiles/principal_architect.md) — Approves change requests, evaluates architectural impacts, and executes lifecycle gates.

## 12. Related Skills
- [tanit-sense-architecture-governance](../tanit-sense-architecture-governance/SKILL.md) — Source-of-truth precedence hierarchy and ADR creation requirements.
- [tanit-sense-data-quality](../tanit-sense-data-quality/SKILL.md) — Evaluation of data contract modifications and freshness implications.
