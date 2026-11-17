# TANITHUB × TANIT-SENSE — ENGINEERING OPERATING MANUAL

> **Autonomous Demand Sensing & Restocking Decision Support System for TanitHub**  
> **Status:** Phase 5 Scaffolded & Validated + B2B Intake Cleaning & Unification Pipelines Active  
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
source .venv/bin/activate  # On Windows PowerShell: .venv\Scripts\Activate.ps1

# 3. Install package with development dependencies
pip install -e ".[dev]"

# 4. Configure environment variables
cp .env.example .env

# 5. Run automated test suite
pytest
```

---

## 2. Directory Architecture

```text
.
├── AGENTS.md                     # Authoritative project constitution & 8 invariants
├── .agents/                      # Agent OS knowledge graph, profiles & skills
│   ├── INDEX.md                  # Full ecosystem index & Obsidian graph map
│   ├── profiles/                 # 9 specialized engineering agent personas
│   └── skills/                   # 13 custom progressive-disclosure skills
├── .github/workflows/            # CI/CD pipelines (ci.yml, cd.yml)
├── data/                         # Local data workspace (binaries/CSVs git-ignored except .gitkeep)
│   ├── intake/                   # Raw B2B Strapi/PostgreSQL & XLSX intake sources
│   ├── processed/                # Normalized, FK-linked B2B CSV tables
│   ├── quarantine/               # Auditable defective, orphan, seed & concurrency logs
│   └── synthetic/                # Reproducible synthetic v1 retail contract datasets
├── docker/                       # Hardened Dockerfiles and Compose stacks
├── docs/                         # ADRs (0001-0007), API specs, and runbooks
├── scripts/                      # ETL pipelines, synthetic generator, DB & test utilities
│   ├── clean_and_link_intake_catalog.py  # Catalog XLSX repair & parent-variation linker
│   ├── clean_and_link_b2b_data.py        # End-to-end B2B cleaning & unification ETL
│   ├── generate_synthetic_data.py        # 4 canonical v1 synthetic retail datasets
│   ├── backup_db.sh / restore_db.sh      # PostgreSQL backup & recovery utilities
│   └── run_tests.sh                      # Quality & coverage gate runner
├── src/tanit_sense/              # Modular Monolith application source
│   ├── api/                      # FastAPI routes and middleware
│   ├── core/                     # Configuration and security primitives
│   ├── domain/                   # Business models and replenishment math
│   ├── ingestion/                # CSV contracts, dé-censuration, and validation
│   ├── forecasting/              # Prophet + XGBoost ensemble and backtesting
│   ├── agents/                   # LangGraph orchestration and DGX vLLM client
│   └── infrastructure/           # DB session, Redis, B2B client, audit log
└── tests/                        # Unit & integration test suite (incl. ETL suites)
```

---

## 3. Core Architectural Invariants

1. **Statistical Core Outside LLMs (`INV-01`):** Time-series forecasting and replenishment optimization (Prophet, XGBoost, EWMA, Croston, ROP, SS, MOQ, volume discounts) execute in deterministic Python. **LLMs NEVER compute numerical forecasts.**
2. **Strict Human-in-the-Loop (`INV-02`):** ZERO automated purchase orders. A store manager must explicitly validate every recommendation.
3. **Multi-Tenancy via PostgreSQL RLS (`INV-03`):** Tenant isolation is enforced at the database engine level via `SET LOCAL app.current_tenant_id`.
4. **Degrade Gracefully (`INV-04`):** Stale required POS/stock data ($> 48\text{h}$) blocks forecasting for the affected store; missing optional external signals are neutralized ($\delta = 0$).
5. **Stockout-Aware Demand Modelling (`INV-05`):** Latent demand dé-censuration (Poisson imputation) during out-of-stock periods ($I_{\text{on\_hand}} == 0$); observed sales $\neq$ true demand.
6. **v1 Scoping (`INV-06`):** Version 1.0 models physical Retailer Store (`Magasins`) SKU demand; wholesale distributor demand is deferred to Horizon 2.
7. **Hardware Separation (`INV-07`):** OVHcloud CPU server (backend/ML) + NVIDIA DGX Spark (AI inference) via encrypted WireGuard VPN (`10.100.0.0/24`).
8. **Strict Idempotency (`INV-08`):** SHA-256 Redis locks (`SETNX`) on all B2B order creation actions prevent duplicate purchase orders.

---

## 4. Data Cleaning & B2B Unification Pipelines

Local data payloads under `data/` are excluded from Git tracking via `.gitignore`. Two deterministic stdlib-only ETL pipelines transform raw exports in `data/intake/` into clean, referentially verified CSVs:

### Catalog Repair & Parent–Variation Linkage (`scripts/clean_and_link_intake_catalog.py`)
- Repairs XML/CSV-corrupted multiline apparel rows, Excel serial timestamps, and split JSON blobs in `products + variations.xlsx` (including both 50-col legacy and 54-col dual-depot variation schemas).
- Links variations to parent products via `product_variations_parent_product_lnk.csv`, normalizes categorical taxonomies (`famille`, color/size, `PRICE`, stock depots `150`/`111`), quarantines `SEED-*` test rows and structural defects into `data/quarantine/zen_quarantine_records.csv`.

### Unified B2B Cleaning & Enrichment ETL (`scripts/clean_and_link_b2b_data.py`)
Combines catalog repairs with Strapi/PostgreSQL B2B exports (`shops`, `depots`, `order_statuses`, non-PII `user_infos` actor profiles, `orders`, ERP sync diagnostics, `order_items`, `order_status_histories`, `Catalog Ownership`, and `Category Hierarchy`) into a normalized, non-redundant schema inside `data/processed/`:
- **`products_b2b_enriched.csv`** & **`products_variations_b2b_clean.csv`** — Products enriched with owner shop, brand, domain, parsed season codes (`code_saison`, reconduit vs seasonal), and deepest non-placeholder category paths; variations linked with `parent_product_id` and sellability/quality flags.
- **`categories_b2b_clean.csv`**, **`shops_b2b_clean.csv`**, **`depots_b2b_clean.csv`**, **`order_statuses_b2b_clean.csv`**, **`actors_b2b_clean.csv`** — Test/seed shops (`Boutique*`, `Test Shop*`), Faker/placeholder depots, and orphan `user_infos` are quarantined; workflow statuses are separated into `PLATFORM_B2B` vs `LEGACY_ECOM_OR_PAYMENT` tracks; depots `150` (`colis`) and `111` (`reassort`) are documented alongside physical depot `ESP`.
- **`orders_b2b_clean.csv`**, **`order_items_b2b_clean.csv`**, **`order_status_histories_b2b_clean.csv`** — Strips test orders (`TEST-PARENT-CHECK`), distinguishes `ROOT` vs `LEAF_CHILD` (`is_analytics_leaf`) to prevent 2× parent-child double counting, fixes child inherited `total_before_reduction`, flags concurrency duplicate parent orders, merges ERP sync attempts/timestamps/customer codes, and quarantines orphaned child items/histories and zero-price blank-EAN rows into `data/quarantine/b2b_quarantine_records.csv`.

*(Note on Windows: ensure `data/intake/products + variations.xlsx` is not locked open in Microsoft Excel before running the B2B ETL.)*

---

## 5. Key Developer Commands

```bash
# Run Ruff linter and formatter check
ruff check .
ruff format --check .

# Run Mypy static type checks
mypy src scripts/__init__.py scripts/clean_and_link_intake_catalog.py scripts/clean_and_link_b2b_data.py

# Run Bandit security scan
bandit -r src scripts/clean_and_link_b2b_data.py -ll -ii

# Execute test suite
pytest --cov=src/tanit_sense --cov-report=term-missing tests/

# Run B2B ETL cleaning & unification pipeline
python -m scripts.clean_and_link_b2b_data

# Run standalone Catalog XLSX repair pipeline
python -m scripts.clean_and_link_intake_catalog

# Generate synthetic retail v1 dataset (for local ML prototyping)
python scripts/generate_synthetic_data.py
```

---

## 6. Architecture Decision Records (ADRs)

Accepted ADRs are located in [`docs/adr/`](docs/adr/):
- [`0001-modular-monolith-architecture.md`](docs/adr/0001-modular-monolith-architecture.md): Selection of Modular Monolith Architecture over Microservices
- [`0002-file-based-batch-intake.md`](docs/adr/0002-file-based-batch-intake.md): File-Based Batch Intake over Streaming Message Brokers
- [`0003-two-level-forecasting-ensemble.md`](docs/adr/0003-two-level-forecasting-ensemble.md): Two-Level Forecasting Ensemble (Meta-Prophet + XGBoost Residuals)
- [`0004-statistical-core-outside-llms.md`](docs/adr/0004-statistical-core-outside-llms.md): Strict Separation of Statistical Core from LLM Inference
- [`0005-postgresql-row-level-security.md`](docs/adr/0005-postgresql-row-level-security.md): Multi-Tenant Isolation via PostgreSQL Row-Level Security (RLS)
- [`0006-wireguard-vpn-topology.md`](docs/adr/0006-wireguard-vpn-topology.md): Hardware Topology Separation & WireGuard Site-to-Site VPN
- [`0007-human-in-the-loop-approval-gate.md`](docs/adr/0007-human-in-the-loop-approval-gate.md): Strict Human-in-the-Loop (HITL) Approval Gate for Restocking
