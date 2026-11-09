---
name: tanit-sense-architecture-governance
description: Architecture governance standards, Architecture Decision Records (ADRs), source-of-truth hierarchy, and change review protocols. Activate when proposing structural design changes or creating ADRs.
color: "#7E57C2"
tags:
  - skill
  - role/principal-architect
  - role/technical-writer
  - domain/governance
---

# Tanit-Sense Architecture Governance Skill

<span style="display:inline-block; background-color:#7E57C2; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/principal-architect</span> <span style="display:inline-block; background-color:#D81B60; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/technical-writer</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/governance</span>

## 1. Description & Purpose
Maintains the architectural integrity and structural coherence of the TanitHub × Tanit-Sense codebase. Prevents architectural erosion, uncontrolled dependency sprawl, and undocumented technical drift.

## 2. Activation Conditions
Activate this skill whenever:
- Proposing or evaluating changes to system boundaries, database schemas, or communication protocols.
- Drafting or modifying Architecture Decision Records (ADRs).
- Reviewing PRs or significant refactoring efforts.
- Reconciling conflicting requirements between business specifications and technical implementation.

## 3. Prerequisites
- `Tanit-Sense_TanitHub_Master_Project_Constitution_and_Agent_Setup.md` Sections 0 & 28.
- Knowledge of the established ADR register (ADR-001 through ADR-007).

## 4. Instructions & Procedures
1. **Source-of-Truth Precedence Hierarchy:**
   1. Explicit, recent decisions from the Project Owner.
   2. Accepted Architecture Decision Records (ADRs) in `docs/adr/`.
   3. Approved Master Constitution and Phase Specifications.
   4. Current approved TanitHub specifications.
   5. Existing implementation and automated test suites.
   6. Agent proposals and external reference materials.
2. **Assertion Classification Rules:**
   - Every statement in documentation or code reviews must be classified:
     * `[CONFIRMED]`: Established decision or invariant.
     * `[PROPOSED]`: Recommended direction; requires evaluation and owner sign-off.
     * `[TO VALIDATE]`: Depends on real data, vendor verification, or business confirmation.
     * `[OPEN]`: Unanswered decision or missing requirement.
     * `[DEPRECATED]`: Superseded decision; must link replacement ADR.
3. **Mandatory ADR Creation Criteria:**
   - Any architectural choice that is difficult to reverse (e.g., database engine, message queue vs. file intake, model framework, security boundary) MUST be documented as an ADR in `docs/adr/NNNN-title.md`.

## 5. Standard Workflow
1. Identify the need for an architectural decision or change.
2. Formulate context, options considered, and trade-off analysis.
3. Draft ADR using standard template (Status, Context, Decision, Consequences).
4. Review with Project Owner / Lead Architect.
5. Upon approval, mark status as `ACCEPTED` and update the master constitution.

## 6. Constraints & Invariants
- **INVARIANT:** An agent must NEVER silently convert a proposal into a confirmed requirement.
- **INVARIANT:** Never delete or overwrite past ADRs; mark them as `DEPRECATED` and reference the replacement.

## 7. Permissions & Authority Boundaries
- Governs architectural standards and documentation lifecycle.

## 8. Expected Outputs & Artifacts
- Architecture Decision Records (`docs/adr/`).
- Updated system diagrams and source-of-truth registers.

## 9. Validation Checklist
- [ ] Is every new architectural decision backed by an approved ADR?
- [ ] Are trade-offs, risks, and consequences clearly documented?
- [ ] Are superseded decisions marked as deprecated rather than erased?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Principal Software Architect
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Principal Software Architect & CTO Technical Lead](../../profiles/principal_architect.md) — System boundaries, ADR register governance, and lifecycle gate enforcement.
- [Technical Writer & Governance Reviewer](../../profiles/technical_writer.md) — Documentation maintenance, constitution integrity, and ADR cataloging.

## 12. Related Skills
- [tanit-sense-change-management](../tanit-sense-change-management/SKILL.md) — 11-step procedure for handling requested architectural modifications.
- [tanit-sense-project-context](../tanit-sense-project-context/SKILL.md) — Core architectural philosophy, invariants, and hardware topology.
