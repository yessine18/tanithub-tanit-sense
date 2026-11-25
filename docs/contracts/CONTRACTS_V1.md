# Tanit-Sense Contract Set v1.0

> **Status:** `[CONFIRMED]` Step 2 contract baseline approved 2026-11-23  
> **Prepared:** 2026-11-23  
> **Scope:** Contract definitions and validation only; no live BI, database, LLM, or purchasing integration

## Contract rules

- Every public contract declares `contract_version = "1.0"`.
- Unknown fields are rejected instead of silently ignored.
- Tenant/store identifiers are UUIDs where the record is store-scoped.
- Datetimes require an explicit timezone.
- Units, source versions, timestamps, and provenance are mandatory where applicable.
- A later breaking change creates a new contract version; it does not silently reinterpret v1.0.
- Store preferences are constraints and presentation context, never observed demand.
- LLM output is never a quantitative source.

## 1. BI forecast result

**Owner:** BI department  
**Consumer:** Tanit-Sense validation and hybrid layer  
**Implementation:** `BIForecastResult`

The future intake envelope adds SHA-256 batch identity, a 24-hour duplicate window, explicit
reprocessing, per-record accepted/quarantined outcomes, visible `FRESH` or `STALE` quality, stable
error codes, and transport-neutral persistence ports. Production transport and storage adapters
remain `[TO VALIDATE]`.

Required information:

- Forecast, tenant, and store identifiers
- Declared grain: `STORE_SKU` or `STORE_CATEGORY`
- SKU or category identifier matching the grain
- Horizon, unit, generated time, data cutoff, and validity date
- Source system and model version
- P50 and P90 quantities
- Confidence score and its definition
- Cold-start flag
- Explicit feature-family disclosure

`[TO VALIDATE]`: delivery method, available grain, horizons, confidence calibration, and whether BI can provide P50/P90.

## 2. Store profile

**Owner:** TanitHub  
**Implementation:** `StoreProfileRecord`

The contract separates:

- Stable profile: name, country, region, catchment, format, category, lifecycle
- Manager preferences: risk posture, objective, delivery cadence, alerts, local context
- Operational constraints: budget, capacity, accepted delivery days, logistics mode
- Source and update timestamp

Lifecycle states: `PRE_OPENING`, `COLD_START`, `ACTIVE`, `INACTIVE`.

## 3. Platform signal

**Owner:** TanitHub  
**Implementation:** `PlatformSignalRecord`

Every signal includes tenant/store scope, optional SKU or category mapping, name, numeric value, unit, event time, observation time, source/version, and provenance reference.

Observation time cannot precede event time. A single record cannot target both SKU and category.

## 4. External market evidence

**Owner:** Tanit-Sense evidence adapters  
**Implementation:** `ExternalMarketEvidenceRecord`

Every evidence item includes geography, entity mapping, type, direction, normalized magnitude, confidence, observation and validity windows, decay model, source URL/version, and provenance reference.

The evaluation artifact adds feature family, `FUTURE`/`ACTIVE`/`EXPIRED` freshness, deterministic
decay factor, decayed score, confidence-weighted score, quantitative-usability flag, limitations,
and opposing-signal conflict detection. It produces normalized evidence only, never forecast units.

The market feature contract groups usable evidence into unit-free `AVAILABLE`, `CONFLICTING`, or
`NO_USABLE_EVIDENCE` families. Readiness and stability reports are explicitly proxy-only and
cannot support accuracy claims. Governed accuracy metrics require real, non-synthetic outcomes.

Missing optional evidence is disclosed and omitted. It is never replaced with an LLM estimate.

## 5. Hybrid forecast and XAI evidence

**Owner:** Deterministic Tanit-Sense quantitative layer  
**Implementation:** `HybridForecastEvidence` and `ForecastDriver`

The output distinguishes:

- BI P50/P90 baseline
- Platform adjustment
- Final P50/P90 result
- Confidence and visible forecast state
- BI and platform model versions
- Driver contributions with evidence references, feature families, and overlap treatment
- Anomaly flags
- Source versions
- Limitations and data cutoff

Visible states: `READY`, `COLD_START`, `STALE`, `CONFLICTING_EVIDENCE`, and `INSUFFICIENT_EVIDENCE`.

Platform drivers declare `EXCLUDE_IF_BI_USED`, `RESIDUALIZED`, or `INDEPENDENT` overlap
treatment. Disclosed overlap is excluded by default; undisclosed feature families are flagged
as unverifiable rather than silently treated as independent.

The manager-facing `XAIExplanationEvidence` artifact preserves the same tenant/store/SKU scope,
state, interval, confidence, cutoff, positive and opposing drivers, anomaly flags, evidence
references, source versions, and limitations. It is created deterministically before any
narrative is requested.

## 6. Business alert

**Owner:** Tanit-Sense alert policy  
**Implementation:** `BusinessAlertContract`

Every alert contains tenant/store scope, affected entity, type, severity, confidence, evidence window, source versions, observed timestamps, recommended action, lifecycle state, deduplication key, and audit history.

Lifecycle: `DETECTED`, `QUALIFIED`, `DELIVERED`, `ACKNOWLEDGED`, `SNOOZED`, `RESOLVED`, `EXPIRED`.

## 7. AI-assisted cart

**Owner:** Tanit-Sense decision workflow  
**Implementation:** `CartProposalContract` and `CartLineContract`

Each line preserves the original recommendation and contains proposed/approved quantities, MOQ, pack multiple, cost, confidence, evidence references, warnings, decision, and override reason.

Overrides, rejections, and removals require a structured reason. Each review transition preserves
the original quantity and appends actor, timestamp, action, resulting quantity, reason, comment,
and simulation status to the line review history.

Cart approval requires:

- No pending lines
- Authenticated approver identifier
- Approval timestamp
- Valid, non-expired proposal

A cart is a proposal and never proof that an order was submitted.

## 8. Manager feedback

**Owner:** TanitHub manager workflow  
**Implementation:** `ManagerFeedbackContract`

Feedback records tenant/store/actor, target, action, reason, comment, original/final quantity when applicable, timestamp, and channel.

Overrides and rejections require a structured reason. Quantity overrides require the final quantity.

## 9. Governed outcome and paired evaluation

**Owner:** BI-approved outcome feed or TanitHub governed platform/intake process
**Implementation:** `GovernedDemandOutcome` and `PairedForecastEvaluationSample`

Every future real label preserves tenant/store/SKU scope, completed period, actual units,
observation time, approved source channel, source version, provenance, finality, and synthetic
status. Direct ERP/POS ingestion is not an approved channel.

BI and hybrid predictions are paired against the same outcome. Forecasts generated after the
evaluation period begins, future cutoffs, partial outcomes, synthetic outcomes, duplicate labels,
and cross-tenant sample sets are rejected. Manager feedback remains decision feedback and is
never used as observed demand.

The comparison reports BI and hybrid metrics separately and exposes paired deltas. It does not
authorize model selection or rollout until cohort, sample-size, drift, and statistical policies
are approved.

## 10. Evaluation policy and release-readiness gate

**Owner:** Project Owner / Principal Architect
**Implementation:** `ForecastEvaluationReleasePolicy` and `ForecastReleaseGateDecision`

The policy explicitly supplies required cohorts, minimum samples, evidence age, expected model
versions, permitted error regression, minimum coverage, required drift checks, and optional
statistical validation. Production values remain `[OPEN]`; test values are fixtures only.

Missing, stale, future, duplicate, cross-tenant, or failed evidence blocks review with typed
reason codes. A fully passing result is only `ELIGIBLE_FOR_OWNER_REVIEW`. Automatic and
production release remain forbidden by contract.

## 11. Owner review, staged rollout, and rollback control

**Owner:** Project Owner / Principal Architect / DevOps and SRE Lead

**Implementation:** `OwnerReleaseReview`, `StagedRolloutPolicy`, and `RolloutStageDecision`

An owner review is bound to one eligible Step 14 decision, tenant, rollout-policy version, and
candidate model version. Approval is authenticated, justified, evidence-referenced, and scoped to
the initial stage only.

Each rollout stage declares its governed scope, observation period, and required monitoring
checks. Missing, stale, future, duplicate, cross-tenant, wrong-stage, or wrong-version evidence
holds promotion. A configured critical threshold failure produces `ROLLBACK_REQUIRED` with an
explicit recovery version and runbook reference.

Passing monitoring is only `ELIGIBLE_FOR_OWNER_DECISION`. Automatic promotion, automated
deployment, and autonomous rollback execution are forbidden by contract.

## 12. Identity and tenant provisioning

**Owner:** TanitHub identity and tenant-provisioning boundary

**Implementation:** `RegistrationIntent`, `VerifiedIdentityEvidence`,
`ProvisioningAuthorization`, `TenantProvisioningCommand`, and `TenantInvitation`

Public registration may provide contact, store, country, and consent-version information only. It
cannot select tenant/store IDs, subscription tier, lifecycle state, application role, or approval.
Tenant provisioning requires matching verified identity evidence plus a separate current
authorization. Tenant invitations require an authenticated tenant administrator, an expiring
window, a tenant role, and the matching verified identity.

Credential storage, provider tokens, email delivery, verification codes, MFA, recovery, session
management, database persistence, and the provider choice remain `[OPEN]`. ADR-0011 confirms the
provider-neutral ownership boundary without selecting a vendor.

## 13. Graceful degradation

| Condition | Required behavior |
|---|---|
| BI result missing | Approved platform path or `INSUFFICIENT_EVIDENCE` |
| BI result stale | `STALE`; no silent use for cart preparation |
| Conflicting evidence | `CONFLICTING_EVIDENCE`; manager review |
| External evidence missing | Omit, disclose, and continue where safe |
| Unsupported contract version | Reject or quarantine |
| Tenant/store scope mismatch | Reject the affected record |
| Invalid one-record input | Quarantine that record; preserve unrelated valid records |
| LLM unavailable | Keep quantitative analytics and cart constraints available |

## 14. Open decisions

- `[TO VALIDATE]` BI transport: approved file, API, or event delivery
- `[TO VALIDATE]` BI grain and identifier mapping
- `[TO VALIDATE]` BI quantiles and confidence definition
- `[TO VALIDATE]` Feature families already used by BI
- `[OPEN]` Production freshness SLAs per contract family
- `[OPEN]` Retention and licensing policy for external evidence
- `[OPEN]` Durable alert/cart persistence and migrations
- `[OPEN]` Feedback handoff contract back to BI
- `[OPEN]` Outcome-label delivery, finality, correction, and retention policy
- `[OPEN]` Minimum sample size, cohort coverage, drift checks, and model-selection criteria
- `[OPEN]` Rollout stages, store cohorts, observation periods, and final release approvers
- `[OPEN]` Monitoring thresholds, escalation routes, rollback target, and audit retention
- `[OPEN]` Identity provider, MFA/recovery, tenant authorization, registration abuse controls,
  invitations, and multi-store organization model

## Step 2 acceptance criteria

- Versioned Pydantic contracts exist for all governed interfaces.
- Tenant, timestamps, units, provenance, uncertainty, and lifecycle states are validated.
- Human approval and original recommendations remain preserved.
- Missing or invalid evidence has explicit behavior.
- Tests cover valid contracts and important rejection cases.
- No live integration, database migration, or accuracy claim is introduced.

