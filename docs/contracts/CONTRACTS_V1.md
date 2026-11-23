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
- Driver contributions with evidence references
- Anomaly flags
- Source versions
- Limitations and data cutoff

Visible states: `READY`, `COLD_START`, `STALE`, `CONFLICTING_EVIDENCE`, and `INSUFFICIENT_EVIDENCE`.

## 6. Business alert

**Owner:** Tanit-Sense alert policy  
**Implementation:** `BusinessAlertContract`

Every alert contains tenant/store scope, affected entity, type, severity, confidence, evidence window, source versions, observed timestamps, recommended action, lifecycle state, deduplication key, and audit history.

Lifecycle: `DETECTED`, `QUALIFIED`, `DELIVERED`, `ACKNOWLEDGED`, `SNOOZED`, `RESOLVED`, `EXPIRED`.

## 7. AI-assisted cart

**Owner:** Tanit-Sense decision workflow  
**Implementation:** `CartProposalContract` and `CartLineContract`

Each line preserves the original recommendation and contains proposed/approved quantities, MOQ, pack multiple, cost, confidence, evidence references, warnings, decision, and override reason.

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

## 9. Graceful degradation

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

## 10. Open decisions

- `[TO VALIDATE]` BI transport: approved file, API, or event delivery
- `[TO VALIDATE]` BI grain and identifier mapping
- `[TO VALIDATE]` BI quantiles and confidence definition
- `[TO VALIDATE]` Feature families already used by BI
- `[OPEN]` Production freshness SLAs per contract family
- `[OPEN]` Retention and licensing policy for external evidence
- `[OPEN]` Durable alert/cart persistence and migrations
- `[OPEN]` Feedback handoff contract back to BI

## Step 2 acceptance criteria

- Versioned Pydantic contracts exist for all nine governed interfaces.
- Tenant, timestamps, units, provenance, uncertainty, and lifecycle states are validated.
- Human approval and original recommendations remain preserved.
- Missing or invalid evidence has explicit behavior.
- Tests cover valid contracts and important rejection cases.
- No live integration, database migration, or accuracy claim is introduced.

