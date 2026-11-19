---
name: tanit-sense-data-quality
description: Data-quality and provenance contracts for BI forecast results, TanitHub platform signals, store profiles, intake exports, external market evidence, and manager feedback. Use when defining validation, freshness, deduplication, quarantine, or graceful-degradation behavior. Excludes direct ERP/POS dependencies.
color: "#00897B"
tags:
  - skill
  - role/data-engineer
  - role/qa-lead
  - domain/data
---

# Tanit-Sense Data Quality Skill

<span style="display:inline-block; background-color:#00897B; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/data-engineer</span> <span style="display:inline-block; background-color:#FDD835; color:#000000; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/qa-lead</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/data</span>

## 1. Description & Purpose
Enforces schema validation, provenance, freshness, tenant isolation, deduplication, and graceful degradation across the pivoted hybrid inputs.

## 2. Activation Conditions
Activate this skill whenever:
- Defining BI forecast, store profile, platform signal, external evidence, manager feedback, or approved intake-export contracts.
- Implementing file ingestion parsers, SHA-256 hashing, or deduplication logic.
- Setting up data freshness checks, anomaly thresholds, or circuit breakers.
- Evaluating drift and quality monitoring such as Evidently.

## 3. Prerequisites
- `phase_2_domain_data_forecasting_spec.md` Section 3.2.
- Pydantic v2 validation mechanics.

## 4. Instructions & Procedures
1. **Governed Input Families:**
   - BI results carry tenant, store, SKU or category, horizon, quantiles, confidence or calibration, generated time, data cutoff, model version, cold-start flag, units, and included feature families.
   - Store profiles separate stable characteristics, manager preferences, operational constraints, and timestamps.
   - Platform signals carry event time, observation time, source, entity mapping, unit, and tenant scope.
   - External evidence carries source, geography, entity mapping, direction, magnitude, confidence, validity window, decay, and provenance.
   - Intake exports remain allowed only through approved schemas and do not create a direct ERP dependency.
2. **Deduplication & Watermarking:**
   - Compute SHA-256 hash of each incoming batch file.
   - Discard duplicate file submissions within a 24-hour window unless explicit `reprocess=true` flag is passed.
   - Use contract-specific business keys and retain source and model versions in deduplication identity.
3. **Graceful Degradation Policy:**
   - Invalid tenant, grain, unit, provenance, or future cutoff blocks the affected result.
   - Missing BI output routes to an approved platform-model path or `INSUFFICIENT_EVIDENCE`.
   - Missing optional external evidence is omitted and disclosed. It is never silently replaced by an LLM estimate.
   - Stale or conflicting inputs remain visible in XAI and alert metadata.

## 5. Standard Workflow
1. Identify the input family and authoritative owner.
2. Validate tenant, schema, grain, units, provenance, timestamps, and versions.
3. Apply idempotency and duplicate checks.
4. Evaluate freshness using the input-specific SLA.
5. Quarantine invalid records with stable error codes and preserve valid independent records.
6. Emit typed quality state for hybrid forecasting, XAI, alerts, and analytics.

## 6. Constraints & Invariants
- **INVARIANT:** Never silently coerce corrupted required fields into zeros.
- **INVARIANT:** A single problematic store or SKU record must never fail the entire batch for unrelated stores.

## 7. Permissions & Authority Boundaries
- Controls ingestion gating and quarantine storage.

## 8. Expected Outputs & Artifacts
- Pydantic contract definitions (`ingestion/contracts.py`).
- Freshness and validation tests (`tests/test_data_quality.py`).

## 9. Validation Checklist
- [ ] Are tenant, grain, units, provenance, cutoff, and model versions validated?
- [ ] Are BI and platform feature families disclosed to prevent double counting?
- [ ] Are stale, missing, or conflicting inputs routed to explicit states?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Data Engineering Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Data Engineer & Ingestion Lead](../../profiles/data_engineer.md) — Implementation of Pydantic contracts, batch hashing, and circuit-breaker handlers.
- [QA & Quality Engineering Lead](../../profiles/qa_lead.md) — Automated verification of ingestion data contracts and circuit-breaker trip conditions.

## 12. Related Skills
- [tanit-sense-stockout-awareness](../tanit-sense-stockout-awareness/SKILL.md) — Preprocessing and latent demand imputation following intake validation.
- [tanithub-domain-knowledge](../tanithub-domain-knowledge/SKILL.md) — Retail SKU BCU master records and merchant store catalog semantics.
