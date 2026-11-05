# TANITHUB × TANIT-SENSE — ENGINEERING OPERATING MANUAL

> **Autonomous Demand Sensing & Restocking Decision Support System for TanitHub**  
> **Status:** Phase 5 Scaffolded & Validated  
> **Target Scale:** 50–200 Retailer Stores (Magasins), 100,000 SKUs  

---

## 1. Quick Start Guide

### Prerequisites
- Python 3.11+
- Git 2.40+
- `uv` (recommended) or `pip`
- Docker & Docker Compose (for containerized deployments)

### Local Environment Setup
```bash
# 1. Clone repository and navigate to root
cd TanitSense_Project_Operating_System

# 2. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install package with development dependencies
pip install -e ".[dev]"

# 4. Configure environment variables
cp .env.example .env

# 5. Run automated test suite
pytest
```

---

## 2. Directory Architecture

```
.
├── .agents/                      # Skills & specialized agent profiles
│   ├── profiles/                 # 9 engineering personas
│   └── skills/                   # 13 custom progressive-disclosure skills
├── .github/workflows/            # CI/CD pipelines (Lint, Test, Docker Scan)
├── data/                         # Intake, processed, quarantine, and synthetic data
├── docker/                       # Hardened Dockerfiles and Compose stacks
├── docs/                         # ADRs, API specs, and runbooks
├── scripts/                      # DB backup/restore, test runner, synthetic generator
├── src/tanit_sense/              # Modular Monolith application source
│   ├── api/                      # FastAPI routes and middleware
│   ├── core/                     # Configuration and security primitives
│   ├── domain/                   # Business models and replenishment math
│   ├── ingestion/                # CSV contracts, dé-censuration, and validation
│   ├── forecasting/              # Prophet + XGBoost ensemble and backtesting
│   ├── agents/                   # LangGraph orchestration and DGX vLLM client
│   └── infrastructure/           # DB session, Redis, B2B client, audit log
└── tests/                        # 16-category test suite (unit, integration, security)
```

---

## 3. Core Architectural Invariants

1. **Deterministic Calculations Outside LLMs:** Time-series forecasting and replenishment optimization (Prophet, XGBoost, EWMA, Croston, ROP, SS, MOQ, C1–C5) execute in Python. **LLMs NEVER compute numerical forecasts.**
2. **Strict Human-in-the-Loop (HITL):** ZERO automated purchase orders. A store manager must explicitly validate every recommendation.
3. **Multi-Tenancy via PostgreSQL RLS:** Tenant isolation is enforced at the database engine level via `SET LOCAL app.current_tenant_id`.
4. **Degrade Gracefully:** Stale required data ($> 48\text{h}$) blocks forecasting; missing optional signals are safely neutralized.
5. **Stockout Awareness:** Latent demand dé-censuration (Poisson imputation) during out-of-stock periods; sales $\neq$ demand.
6. **Hardware Separation:** OVHcloud CPU server (backend/ML) + DGX Spark (AI inference) via WireGuard VPN (`10.100.0.0/24`).
7. **Strict Idempotency:** SHA-256 Redis locks on all B2B order creation actions ensure zero duplicate purchase orders.

---

## 4. Key Developer Commands

```bash
# Run Ruff linter and formatter
ruff check .
ruff format --check .

# Run Mypy static type checker
mypy src

# Execute full test suite with coverage
pytest --cov=src/tanit_sense --cov-report=term-missing tests/

# Generate synthetic retail dataset
python scripts/generate_synthetic_data.py
```

---

## 5. Architecture Decision Records (ADRs)

Accepted ADRs are located in `docs/adr/`:
- `ADR-0001`: Selection of Modular Monolith Architecture over Microservices
- `ADR-0002`: File-Based Batch Intake over Streaming Message Brokers
- `ADR-0003`: Two-Level Forecasting Ensemble (Meta-Prophet + XGBoost Residuals)
- `ADR-0004`: Strict Separation of Statistical Core from LLM Inference
- `ADR-0005`: Multi-Tenant Isolation via PostgreSQL Row-Level Security (RLS)
- `ADR-0006`: Hardware Topology Separation & WireGuard Site-to-Site VPN
- `ADR-0007`: Strict Human-in-the-Loop (HITL) Approval Gate for Restocking
