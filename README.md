# TANITHUB × TANIT-SENSE

Tanit-Sense is TanitHub's store decision-intelligence layer. The architecture accepted on
2026-11-19 consumes governed BI forecast results and combines them with TanitHub-owned store
context, platform signals, operational constraints, and external market evidence.

It does **not** require direct ERP or POS ingestion. Numerical forecasts, uncertainty,
attribution, replenishment quantities, prices, and constraints execute outside LLMs. The LLM
only explains verified evidence. No purchase action proceeds without explicit authenticated
store-manager approval.

## Source of truth

1. `AGENTS.md`
2. Accepted ADRs under `docs/adr/`
3. `Tanit-Sense_TanitHub_Master_Project_Constitution_and_Agent_Setup.md`
4. Agent profiles and skills under `.agents/`

ADR-0008 through ADR-0010 supersede the pre-pivot intake, forecasting, dashboard, cart, and
alert assumptions. Deprecated ADRs remain as architectural history.

## Current flow

1. Validate the BI result, platform signals, tenant scope, units, and provenance.
2. Produce a deterministic hybrid result from the BI baseline and approved platform model.
3. Expose uncertainty, baseline, adjustment, drivers, anomalies, freshness, and limitations.
4. Route evidence into analytics, prioritized business alerts, or a proposed cart.
5. Let the manager accept, edit, reject, snooze, or override within deterministic constraints.
6. Require explicit final approval before an idempotent draft purchase order is submitted.

Visible evidence states include `READY`, `COLD_START`, `STALE`, `CONFLICTING_EVIDENCE`, and
`INSUFFICIENT_EVIDENCE`. Missing evidence never authorizes an LLM-generated quantity.

## Repository structure

```text
.
├── .agents/                 # Current profiles, skills, and open-source foundation registry
├── .github/workflows/       # CI/CD definitions
├── alembic/                 # Database migration history; forward migration is pending
├── data/                    # Protected intake workspace; cleanup does not modify it
├── docker/                  # Development and production container definitions
├── docs/adr/                # Immutable architecture decision history
├── scripts/                 # Intake/catalog utilities, backup, restore, and test runners
├── src/tanit_sense/
│   ├── agents/              # Hybrid evidence orchestration and bounded explanations
│   ├── api/                 # Health, alert readiness, and authenticated HITL approval
│   ├── dashboard/           # Architecture-aligned analytics shell
│   ├── domain/              # Actor and deterministic replenishment rules
│   ├── forecasting/         # Model-agnostic evaluation and registry telemetry
│   ├── ingestion/           # BI/platform/external-evidence contracts and validation
│   └── infrastructure/      # RLS database, audit, cache, and B2B integration
└── tests/                   # Contract, security, constraint, and integration checks
```

The scripts that normalize existing intake exports are retained because `data/intake/` is an
approved source. They require a subsequent field-level refactor to remove legacy synchronization
diagnostics while preserving catalog, store, supplier, order, and constraint information.

## Development

```bash
python -m venv .venv
pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
```

Copy `.env.example` to `.env` for local development. Never commit real credentials.

## Store-manager UX proof of concept

The `/dashboard` route exposes a UX prototype for stakeholder testing. It
uses a read-only snapshot derived from `data/Book1.xlsx` for the seven rows classified as
`RETAIL_STORE`. Forecasts, market signals, explanations, confidence, alerts, inventory, MOQ
assumptions, and cart actions are deterministic simulations. The POC does not call an AI service,
a supplier service, or a purchasing integration.

The standalone POC needs only Node.js and has no package dependencies:

```powershell
node .\scripts\run_dashboard_poc.js
```

For backend development after Python and the project dependencies are installed, the same route
can instead be served through FastAPI:

```powershell
python -m uvicorn tanit_sense.api.main:app --reload
```

Open `http://127.0.0.1:8000/dashboard`, enter any manager name, and select a store. COSMOS and
FENEC demonstrate the cold-start experience; the five Barsha stores demonstrate workbook-backed
platform activity. In local FastAPI development, a short-lived simulated session connects the POC
to the authenticated store-profile API using process-memory persistence. The token remains only in
page memory, and the adapter is unavailable outside development. The standalone Node.js server
visibly falls back to browser-only state. Simulated final approval never creates an order.

## Architecture decisions

- ADR-0001: modular monolith
- ADR-0002: deprecated file/POS intake assumptions
- ADR-0003: deprecated fixed Prophet/XGBoost/Croston ensemble
- ADR-0004: statistical core outside LLMs
- ADR-0005: PostgreSQL RLS tenant isolation
- ADR-0006: OVHcloud/DGX WireGuard topology
- ADR-0007: strict human approval gate
- ADR-0008: decoupled hybrid forecasting inputs
- ADR-0009: explainable AI-assisted analytics
- ADR-0010: AI-assisted cart and alert lifecycle
- ADR-0011: provider-neutral identity and tenant-provisioning boundary

See `docs/ARCHITECTURE_PIVOT_SUMMARY.md` for the pivot rationale and implementation boundaries.
