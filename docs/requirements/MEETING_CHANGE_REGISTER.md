# Meeting and Change Register

> **Purpose:** Preserve decisions, proposed changes, and meeting outcomes without silently rewriting approved architecture.  
> **Owner:** Project Owner / Principal Architect  
> **Status:** Active from 2026-11-23

## Change procedure

For every non-trivial change:

1. Record the business or technical reason.
2. Identify affected requirements, contracts, code, tests, documentation, agents, and skills.
3. Classify the change as backward-compatible or breaking.
4. Review security, tenant-isolation, data, and migration implications.
5. List affected tests and acceptance criteria.
6. Present alternatives and a recommendation.
7. Obtain Project Owner approval for breaking or architectural changes.
8. Implement in a small, reviewable increment.
9. Test and report actual results.
10. Update requirements and related skills.
11. Create or supersede an ADR when the decision changes architecture.

## Active register

| Change ID | Date | Source | Requested or discovered change | Affected steps/artifacts | Compatibility | Status | Decision / next action |
|---|---|---|---|---|---|---|---|
| CHG-001 | 2026-11-23 | BI ZEN presentation and specification | Add the BI department solution as formal context and clarify the BI-to-Tanit-Sense boundary. | Step 1, Step 2 contracts, Step 7 hybrid flow, ADR-0008 interpretation | Non-breaking clarification; may expose future contract changes | Accepted as provisional baseline | Use the open questions in the BI meeting; version affected contracts when answers arrive. |
| CHG-002 | 2026-11-23 | Project Owner feedback | Keep one concise summary log for completed roadmap steps. | Step completion and reporting workflow | Non-breaking documentation change | Accepted | Append only necessary outcomes, problems, notes, alerts, and next actions to `IMPLEMENTATION_STEP_SUMMARIES.md`. |
| CHG-003 | 2026-11-23 | Step 2 implementation | Introduce strict v1.0 contracts for the nine governed interfaces without live integrations or database changes. | Contracts, simulated orchestration, validation tests, Step 3 fixtures | Backward-compatible scaffold update; BI field changes may require a new version | Accepted | Validate open BI fields in the meeting; version or map the contract if confirmed BI fields differ. |
| CHG-004 | 2026-11-23 | Step 3 implementation | Add controlled synthetic scenarios for normal and degraded forecast states. | Simulation fixtures, orchestration tests, Step 4 UX states | Non-breaking test and development fixture addition | Accepted | Use the six scenarios for UX testing; never use them for accuracy claims. |
| CHG-005 | 2026-11-23 | Step 4 implementation | Expose all controlled states in the store-manager POC and block cart approval for unsafe evidence. | Dashboard, XAI, alerts, cart states, UX tests | Non-breaking POC enhancement | Accepted | Validate the interaction with store managers through the Step 5 feedback flow. |
| CHG-006 | 2026-11-23 | Step 5 implementation | Add structured browser-session UX feedback and a proposed acceptance rule for all controlled scenarios. | Feedback contracts, dashboard evaluation page, UX tests | Non-breaking POC enhancement | Accepted | Validate the proposed 3/5 threshold and all-scenarios rule with project stakeholders. |
| CHG-007 | 2026-11-23 | Step 6 implementation | Add deterministic business-alert lifecycle, deduplication, priority, audit history, and manager actions. | Alert contracts, dashboard alerts, lifecycle tests | Backward-compatible contract and POC enhancement | Accepted | Keep browser-session simulation until authenticated tenant persistence and channel policies are approved. |
| CHG-008 | 2026-11-23 | Step 7 implementation | Extract deterministic BI/platform fusion and add explicit feature-family overlap handling. | Forecast contracts, orchestration, XAI evidence, controlled scenarios | Backward-compatible contract and orchestration enhancement | Accepted | Validate BI feature disclosure and permitted overlap treatments before production integration. |
| CHG-009 | 2026-11-23 | Step 8 implementation | Add a deterministic XAI artifact, manager-facing provenance, and numerical consistency guard for simulated narratives. | XAI contract, orchestration, DGX fallback, dashboard, tests | Backward-compatible contract and POC enhancement | Accepted | Validate production attribution and evidence-reference formats before live BI or DGX integration. |
| CHG-010 | 2026-11-23 | Step 9 implementation | Add structured cart-line review, reasons, preserved originals, simulated audit history, and final approval gates. | Cart contracts, review domain, dashboard, tests | Backward-compatible contract and POC enhancement | Accepted | Keep final approval simulation-only until authenticated revalidation, durable audit, and B2B integration are approved. |
| CHG-011 | 2026-11-23 | Step 10 implementation | Add transport-neutral BI batch validation, per-record quarantine, 24-hour deduplication, and tenant-explicit persistence ports. | BI intake contracts, data-quality boundary, future persistence adapters, tests | Backward-compatible contract addition | Accepted | Confirm transport and schema with BI before implementing production adapters; no new ADR until a production protocol is selected. |
| CHG-012 | 2026-11-23 | Step 11 implementation | Add external market provider ports, deterministic freshness/decay assessment, conflict flags, and POC provenance. | External evidence contracts, market intelligence domain, dashboard, tests | Backward-compatible contract and POC enhancement | Accepted | Validate providers, licensing, refresh, decay, and calibration before any live adapter or signal-to-unit model. |
| CHG-013 | 2026-11-23 | Step 12 implementation | Add unit-free market feature vectors, readiness/stability proxies, and governed accuracy-label gates. | Market feature contracts, evaluation boundary, POC readiness display, tests | Backward-compatible evaluation enhancement | Accepted | Use proxy metrics only until governed real outcomes exist; require separate approval before feature-to-unit modeling. |
| CHG-014 | 2026-11-24 | Step 13 implementation | Add governed outcome labels, paired BI/hybrid evaluation, and leakage/finality gates. | Outcome contract, evaluation boundary, POC status, tests | Backward-compatible contract and evaluation enhancement | Accepted | Keep model-selection claims blocked until cohort, sample-size, drift, and statistical policies are approved. |
| CHG-015 | 2026-11-24 | Step 14 implementation | Add configurable evaluation policy, drift/statistical evidence gates, and owner-review eligibility. | Evaluation policy, release gate, POC status, tests | Backward-compatible governance and evaluation enhancement | Proposed for owner feedback | Confirm production thresholds and methods later; passing gates never authorizes automatic release. |

## Meeting record template

### Meeting ID and date

- **Meeting:**
- **Date:**
- **Participants:**
- **Source documents or demonstrations:**

### New evidence

- `[CONFIRMED]`
- `[PROPOSED]`
- `[TO VALIDATE]`
- `[OPEN]`

### Decisions

| Decision ID | Decision | Owner | Effective step | Replaces | ADR required? |
|---|---|---|---|---|---|
| | | | | | |

### Impact analysis

- **Requirements:**
- **Data contracts:**
- **Security and tenant isolation:**
- **UX and manager workflow:**
- **Agents and tools:**
- **Tests:**
- **Deployment and operations:**
- **Backward compatibility:**
- **Rollback:**

### Actions and alerts

| Action | Owner | Target step/date | Status | Blocking? |
|---|---|---|---|---|
| | | | | |

