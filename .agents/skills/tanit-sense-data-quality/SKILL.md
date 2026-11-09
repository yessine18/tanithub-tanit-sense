---
name: tanit-sense-data-quality
description: Data quality contracts, Pydantic schemas, SHA-256 deduplication, freshness circuit breakers, and graceful degradation rules for the 4 canonical CSV intake manifests. Activate when building data ingestion, validation, or ETL pipelines.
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
Enforces enterprise-grade data hygiene, schema validation, and pipeline reliability. Preserves the foundational project invariant: **Degrade gracefully: block required, neutralise optional.**

## 2. Activation Conditions
Activate this skill whenever:
- Defining or updating Pydantic models for the 4 CSV intake manifests (`sales_daily.csv`, `inventory_snapshot.csv`, `external_signals.csv`, `supplier_catalog.csv`).
- Implementing file ingestion parsers, SHA-256 hashing, or deduplication logic.
- Setting up data freshness checks, anomaly thresholds, or circuit breakers.
- Integrating Evidently AI data drift and quality suites.

## 3. Prerequisites
- `phase_2_domain_data_forecasting_spec.md` Section 3.2.
- Pydantic v2 validation mechanics.

## 4. Instructions & Procedures
1. **The 4 Canonical CSV Contracts:**
   - `sales_daily.csv`: `store_id (UUID)`, `date (YYYY-MM-DD)`, `sku_bcu (str)`, `units_sold (int >= 0)`, `gross_revenue_tnd (float >= 0.0)`, `returns_cod_units (int >= 0)`.
   - `inventory_snapshot.csv`: `store_id (UUID)`, `date (YYYY-MM-DD)`, `sku_bcu (str)`, `on_hand_units (int >= 0)`, `in_transit_units (int >= 0)`, `unit_shelf_price_tnd (float > 0.0)`.
   - `external_signals.csv`: `date (YYYY-MM-DD)`, `geo_zone (str)`, `temp_celsius (float)`, `precipitation_mm (float >= 0.0)`, `payday_multiplier (float [1.0, 1.4])`, `social_trend_score (float [0.0, 100.0])`.
   - `supplier_catalog.csv`: `supplier_id (UUID)`, `sku_bcu (str)`, `carton_pack_qty (int >= 1)`, `c1_price (float > 0.0)`, `c2_price..c5_price (float)`, `available_stock (int >= 0)`, `zenlog_sla_days (int >= 1)`.
2. **Deduplication & Watermarking:**
   - Compute SHA-256 hash of each incoming batch file.
   - Discard duplicate file submissions within a 24-hour window unless explicit `reprocess=true` flag is passed.
   - Deduplicate rows on `(store_id, date, sku_bcu)` composite primary keys.
3. **Graceful Degradation Policy:**
   - **Required Signals (POS sales, Inventory):** If data is corrupted, malformed, or $> 48\text{h}$ stale, **BLOCK** forecasting and card generation for the affected store. Emit an administrative alert.
   - **Optional Signals (Weather, Social Trends):** If external APIs fail or are stale, **NEUTRALIZE** the signal ($\delta_k = 0$, multiplier $= 1.00$). The core forecast must proceed.

## 5. Standard Workflow
1. Ingest raw CSV from `data/intake/`.
2. Validate file SHA-256 against processed batch register.
3. Parse and validate rows using strict Pydantic schemas.
4. Execute circuit breaker checks: verify date freshness $\le 48\text{h}$.
5. Quarantine invalid rows with detailed error logs; commit valid rows in an atomic transaction.

## 6. Constraints & Invariants
- **INVARIANT:** Never silently coerce corrupted required fields into zeros.
- **INVARIANT:** A single problematic store or SKU record must never fail the entire batch for unrelated stores.

## 7. Permissions & Authority Boundaries
- Controls ingestion gating and quarantine storage.

## 8. Expected Outputs & Artifacts
- Pydantic contract definitions (`ingestion/contracts.py`).
- Freshness and validation tests (`tests/test_data_quality.py`).

## 9. Validation Checklist
- [ ] Are malformed CSV headers rejected immediately?
- [ ] Does stale POS data (> 48h) trip the circuit breaker and halt forecasting?
- [ ] Are optional signal failures safely neutralized without crashing pipelines?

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
