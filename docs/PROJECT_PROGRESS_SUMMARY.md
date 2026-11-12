# TanitHub × Tanit-Sense — What We Built So Far (Simple Guide)

> **Purpose:** A plain-English summary of everything built, cleaned, verified, and running in this project right now—with zero technical jargon overload.

---

## 1. The Big Picture (In One Sentence)

We turned raw B2B fashion/retail spreadsheets into a **verified software platform + live monitoring dashboard** that diagnoses real stock and pricing problems today, and has its forecasting engine, safety rules, and manager-approval workflow ready for store sales data tomorrow.

---

## 2. Strictly Real Data Only (No Fake Numbers)

Earlier, we deleted all sample/fake CSV files so your project stays 100% honest:
- **`data/synthetic/`** is **empty** (`0` fake datasets).
- **`data/intake/`** holds your original raw B2B exports (catalog, orders, depots, actor profiles, statuses).
- **`data/processed/`** holds **10 clean, linked CSV tables** (`18,063` clean rows across the whole workspace).
- **`data/quarantine/`** safely isolates **`1,254` broken or incomplete rows** so bad data never corrupts decisions.

---

## 3. What Your Real Data Already Tells Us

Using the real B2B exports (`2026-10-12` to `2026-10-20`), the backend diagnostics and dashboard calculate these live facts automatically:

### Catalog & Warehouse Health
- **1,191 parent styles** (`995` active, `196` inactive) and **15,250 size/color variations**.
- **20,357 physical units** in warehouses today: **10,797 units** in Depot `150` and **9,560 units** in Depot `111`.
- Only **2,696 variations (17.7%)** are currently in stock (`12,554` are out of stock), and **2,058 variations** are completely clean and sellable.
- **Pricing & Margin Alerts:** Average wholesale gross margin is **51.3%** (up to **78.8%**), but **1 active SKU (`40BFED06`)** is accidentally priced at a **-14.01% loss** (`current_price` below `prix_negoce`), alongside catalog hygiene issues like **`2,001` variations marked on sale below regular price** and **`1,204` active variations under inactive parent products**.

### Store B2B Orders & Fulfillment
- **68 parent orders** were split cleanly into **84 leaf store orders** totaling **1,506 units** (**54,223.87 TND** wholesale value) across **41 parent styles** and **414 EAN-13 barcodes**.
- **Order Workflow Status:**
  - **62** synced smoothly to ERP (median ERP sync speed: **21.41 seconds**; median master validation time: **20.55 minutes**).
  - **7** held for stock split issues (`ON_HOLD_STOCK`), **5** rejected by master, and **4** pending master approval.
- **Top Stores & Demand Mix:** `BARSHA` stores drove almost all B2B volume (led by `BARSHA TANIOUR` with **15,397.77 TND / 454 units**), heavily weighted toward **Women (`734` units)** and **Teen Women (`364` units)**, ordered mostly as full boxes (**`1,409` colis units** vs. **`97` reassort units**).

---

## 4. What Software Components Are Built & Working

Think of the system as **6 building blocks** working together inside `src/tanit_sense/`:

### 1) Data Gatekeeper & Hidden-Demand Repair (`ingestion/`)
- Validates incoming store files and **blocks forecasting** if store sales data is older than 48 hours.
- **Stockout Awareness:** Knows that *zero sales when a shelf is empty (`stock = 0`)* does **not** mean zero demand—it estimates lost demand from nearby open days so future orders don't shrink by mistake.

### 2) Replenishment Math & Pricing Calculator (`domain/`)
- Calculates safety stock, reorder points, full-carton rounding (**PCB multiples**), Minimum Order Quantities (**MOQ**), volume discount tiers, and the **+3% G. Flux** platform fee deterministically in Python—**AI never guesses numbers**.
- Computes all real B2B catalog and store order diagnostics directly from `data/processed/`.

### 3) Demand Forecasting Engine (`forecasting/`)
- Builds time-safe historical features (never peeking at future dates).
- Automatically picks the right model per product behavior:
  - Steady products → **Prophet + XGBoost** trend/seasonality ensemble.
  - Spiky products → **Huber XGBoost**.
  - Rare/slow products → **Croston (SBA)**.
- Adjusts forecasts for Cash-on-Delivery (COD) return rates, tests accuracy over rolling past windows, and logs experiments to MLflow (with automatic offline fallback).

### 4) AI Explainer + Strict Human Approval Lock (`agents/` + `api/v1/approval.py`)
- Uses a 6-step workflow to prepare clear restock recommendation cards.
- **Strict Safety Rule:** The system **cannot** place an automatic B2B order. Every purchase waits for a human store manager to explicitly click **Approve**, **Edit Quantity & Approve**, **Reject** (with a required reason), or **Snooze for 48 hours**.
- Cleans suspicious text ("prompt-injection protection") before talking to the optional DGX Spark AI server—and if the AI server is offline, writes a clean rule-based summary automatically.

### 5) Security & Multi-Store Separation (`core/`, `api/auth.py`, `infrastructure/`)
- Stores are isolated from each other at the database level (PostgreSQL Row-Level Security) and checked via signed login tokens (**JWT + role permissions**).
- Uses cryptographic **idempotency keys** so clicking "Approve" twice never creates duplicate purchase orders, plus **HMAC signatures** for WhatsApp/Telegram approval clicks.

### 6) Branded Live Monitoring Dashboard (`dashboard/` + `/api/v1/monitor/overview`)
- A custom web dashboard (not Streamlit), styled to your brand palette (**Midnight Navy `#141B34`**, **Terracotta `#C74D26`**, **Emerald Teal `#0D7A6B`**, **Charcoal `#12141D`**, **IBM Plex Sans** & **Inter**).
- Gives you **4 interactive views** with hover tooltips, donuts, histograms, bar charts, timelines, search, and JSON export:
  1. **Overview:** Top KPIs, daily B2B velocity chart, order status donut, warehouse stock split, and M0–M4 milestone progress bars.
  2. **Catalog & Stock:** Margin buckets, in-stock vs. out-of-stock pie, quality defect rankings, and loss-making SKU table.
  3. **Orders & Stores:** Wholesale spend by store, colis vs. reassort pie, seasons mix, and top ordered styles.
  4. **Project & Code:** Live counts of your data files (`24`), Python modules (`48` files / `4,500` lines), automated tests (`69` test functions across `16` suites), and architecture docs (`7` ADRs, `13` skills).

---

## 5. Dashboard Guide: Every Number, Origin, Meaning & Honest Status

When you open **`http://127.0.0.1:8000/dashboard`**, the page fetches live JSON from `GET /api/v1/monitor/overview` (computed by `src/tanit_sense/domain/project_monitor.py` and `src/tanit_sense/domain/b2b_diagnostics.py`). Below is what every number means and whether it is **measured live** or an **authored status indicator**.

### A. Sidebar & Top Command Bar
- **`0 Synthetic CSVs · Real Only`:** Counts files in `data/synthetic/` at runtime (`0` = no fake CSVs exist in `data/`).
- **`Window: 2026-10-12 → 2026-10-20`:** Earliest and latest `created_at` date inside `data/processed/orders_b2b_clean.csv`.
- **`Quarantine: 1,254 rows`:** Live row total of `data/quarantine/b2b_quarantine_records.csv` (`424` rows) + `zen_quarantine_records.csv` (`830` rows)—corrupted or incomplete records blocked from analytics.
- **Search / `Refresh` / `Export JSON` / `API Docs`:** Filters charts/tables in your browser, re-scans disk, downloads the raw JSON snapshot, or opens Swagger API docs (`/api/v1/docs`).

### B. Tab 1 — `Overview`
- **KPI 1 — `Cleaned Rows: 18,063` (`24 files`):** Live sum of cleaned CSV rows across the 10 files in `data/processed/`, plus the count of real files across `intake/` (`12`), `processed/` (`10`), and `quarantine/` (`2`). *(Its teal progress bar is fixed at 100% to indicate zero synthetic contamination.)*
- **KPI 2 — `Leaf Order Volume: 54,223.87 TND` (`84 orders`):** Real wholesale total from `order_items_b2b_clean.csv` linked only to `is_analytics_leaf == "true"` rows in `orders_b2b_clean.csv` (`1,506` units across `41` parent SKUs), avoiding double-counting split parent orders. Its bar width (`62 / 84 ≈ 74%`) shows ERP-synced progress.
- **KPI 3 — `Physical Units: 20,357` (`1 loss SKU`):** Sum of `stock_physical_150` (`10,797`) + `stock_physical_111` (`9,560`) in `products_variations_b2b_clean.csv`. Shows `2,696` in-stock variations (`~17.7%` bar fill) and flags `40BFED06` (`-14.01%` margin).
- **KPI 4 — `Code & Verification: 4,500 LOC` (`69 tests`):** Live count of Python source lines across `48` files in `src/tanit_sense/`, `69` `def test_*` functions across `tests/`, `7` ADRs, and `13` skills. *(Its `92%` bar fill is a static visual indicator, separate from actual `94%` pytest coverage.)*
- **`Daily B2B Wholesale Velocity (TND)`:** Daily totals from `2026-10-12` to `2026-10-20`. Dark Navy bars = clean days; Terracotta bars = days containing `ON_HOLD_STOCK` orders; Teal trend line = daily TND movement (peaking on `2026-10-19`).
- **`Leaf Order Status Mix` (`84 LEAF ORDERS`):** `ERP Synced` `62` (`73.8%`), `Stock Hold` `7` (`8.3%`), `Master Rejected` `5` (`6.0%`), `Pending Master` `4` (`4.8%`), `In Review / Other` `6` (`7.1%`) — sums all `84` leaf orders to `100.0%`.
- **`Ordered Units by Family`:** From `order_items_b2b_clean.csv`: `WOMEN` `734` (`48.7%`), `TEEN_WOMEN` `364` (`24.2%`), `MAN` `272` (`18.1%`), `TEEN_MEN` `136` (`9.0%`).
- **`Depot 150 vs. Depot 111`:** Compares physical stock (`10,797` vs. `9,560`) and virtual pipeline stock (`23,046` vs. `0`) from `products_variations_b2b_clean.csv`.
- **`What We Built & Next Real-Data Gates` (`M0`–`M4`):**
  - *Honest note:* Milestone percentages (`M0: 100%`, `M1: 92%`, `M2: 85%`, `M3: 85%`, `M4: 35%`) are **authored status estimates**, not CI-measured scores. `M0` & `M1` run on your real B2B CSVs today; `M2` (Forecasting) & `M3` (LangGraph/HITL) have finished, unit-tested code using in-memory test inputs while waiting for real store POS files; `M4` (Docker/OVHcloud/DGX Spark deployment) is scripted and awaiting live server setup.

### C. Tab 2 — `Catalog & Stock`
- **`Total Styles: 1,191` (`995` active, `196` inactive)** and **`Ready Variations: 2,058 / 15,250` (`13.5%` cleanly sellable):** Read live from `products_b2b_enriched.csv` and `products_variations_b2b_clean.csv`.
- **`Avg Gross Margin: 51.3%` (`-14.0%` min to `78.8%` max):** Calculated per parent product as `((current_price_tnd - prix_negoce_tnd) / current_price_tnd) * 100`.
- **`Depot Physical Total: 20,357`:** `10,797` (Depot `150`) + `9,560` (Depot `111`). *(The `53%` bar width is static shorthand matching Depot 150's ~53% share.)*
- **`Product Gross Margin Histogram`:** Real count per profitability bracket (`<0% Loss`: `1`, `0–30%`: `3`, `30–50%`: `527`, `50–65%`: `613`, `65%+`: `39`).
- **`Variation Stock Status` & `Variation Quality Defects`:** `2,696` `INSTOCK` (`17.7%`) vs. `12,554` `OUTOFSTOCK` (`82.3%`), plus exact counts of quality issues (`SALE_BELOW_REGULAR`: `2,001`, `INACTIVE_PARENT_ACTIVE_VARIATION`: `1,204`, `ZERO_OR_MISSING_PRICE`: `473`, etc.).
- **`Negative Gross-Margin Parent SKUs` Table:** Surfaces underpriced SKUs (`40BFED06` at `-14.01%`) for immediate commercial fix.

### D. Tab 3 — `Orders & Stores`
- **`Root → Leaf Splits: 68 → 84`:** Shows how `68` parent B2B orders split across `84` store-level execution orders (`4` duplicate split rows deduplicated cleanly).
- **`Master Latency: 20.55 min` & `Sync Speed: 21.41 sec`:** Live medians of `approval_duration_minutes` and `erp_sync_lag_seconds` from `orders_b2b_clean.csv`. *(The `75%` bar under Master Latency and `68%` bar under Ordered Catalog are decorative; `Sync Speed`'s `62/84` bar is computed live.)*
- **`Wholesale Spend by Magasin` & `Store Fulfillment Summary`:** Real spend and units per store (`BARSHA TANIOUR` `15,397.77 TND / 454 units`, `BARSHA SOUKRA` `11,692.13 TND`, `BARSHA MOUROUJ` `11,482.51 TND`, `BARSHA Borgo Mall` `7,780.08 TND`, `BARSHA SALTNIA` `7,611.40 TND`, `E-commerce` `259.98 TND`).
- **`Colis vs. Reassort Units` & `Season Demand Mix`:** `1,409` box-pack (`colis`) units vs. `97` piece (`reassort`) units, and breakdown by season code (`26W`: `1,100`, `26A`: `270`, `25W`: `86`, `26S`: `32`, `26R`: `18`).
- **`Top Ordered Parent SKUs`:** Highest-volume garments (`43BMOPD00` Pull `160` units, `43BTFPNTD03` Jeans Palazzo `120` units, `43BRGD01` Cardigan `99` units).

### E. Tab 4 — `Project & Code`
- **Live Repo Audit (`Source Lines of Code by Layer`, `Test Distribution & ADRs`, `Real Workspace Data Inventory`):** Every table and chart here is scanned directly from disk (`4,500` LOC across `core`, `domain`, `ingestion`, `forecasting`, `agents`, `infrastructure`, `api`; `58` unit + `11` integration test functions; `7` ADRs; `24` data files across `intake`, `processed`, and `quarantine`). Note that `69` counts all `def test_*` functions in `tests/`, while `pytest` currently runs `68 passed, 1 skipped` locally (because the live PostgreSQL test is skipped until Postgres is started).

### F. Quick Truth Table: Made vs. Mentioned

| Dashboard Area | Real & Live Today | Authored / Built Ahead |
|---|---|---|
| **B2B Catalog, Margins, Depots, Stores, Orders** | 100% live from `data/processed/` & `data/quarantine/` | — |
| **Repo Code, ADRs, Skills, Test Counts, File Sizes** | 100% live scanned from disk (`src/`, `tests/`, `docs/`, `data/`) | — |
| **Milestone % (`M0–M4`) & 5 Decorative Card Bars** | Reads file/ADR counts inside descriptions | Percentages (`100%/92%/85%/85%/35%`) and non-ratio KPI bar fills (`Cleaned Rows`, `LOC`, `Master Latency`, `Ordered Catalog`, `Depot Total`) are manual indicators |
| **Forecasting (`M2`) & HITL Approvals (`M3`)** | Python code + LangGraph + FastAPI routes built and unit-tested | Not generating live store forecasts in the UI yet — waiting for real store POS daily sales/stock CSVs & live Postgres/DGX Spark |

---

## 6. How We Verified Everything

After our final dashboard edits, every automated check passed:
- **Full Backend & Core Tests (prior to CSS/JS layout polish):** `pytest tests/` ran `68 passed, 1 skipped` (`1` live-PostgreSQL RLS test skipped locally), `mypy src` passed (`48` files, `0` issues), `bandit` passed (`3,758` LOC scanned, `0` issues).
- **After Latest Layout & Visual Polish:** `ruff format --check .` (`108` files formatted), `ruff check .` (`0` issues), `pytest tests/unit/test_project_monitor_dashboard.py` (`2 passed in 0.36s`), and live browser verification at `http://127.0.0.1:8000/dashboard` (`0` console/network errors, `0` horizontal overflow).

---

## 7. What Is Left to Reach Full Live Store Autopilot

Right now all the software brains, math, safety gates, and B2B diagnostics are built and tested. The remaining steps depend on **connecting your live infrastructure and store-level POS data**:
1. **Add real store POS exports** (daily store sales + daily store inventory per Magasin/SKU) so the forecasting engine trains on real retail store demand rather than unit-test fixtures.
2. **Start live PostgreSQL + Redis** (via Docker on OVHcloud or locally) to run the live database migrations (`alembic`) and multi-tenant RLS integration tests.
3. **Connect DGX Spark over WireGuard VPN** for live AI explanations (already optional with safe fallback) and live TanitHub B2B checkout credentials when store managers start approving real restocks.
