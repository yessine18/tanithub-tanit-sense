# TanitHub × Tanit-Sense — Data Lineage & Pipeline Architecture Guide
> **Daily Meeting Companion & Executive Reference**  
> *Everything you need to understand, explain, and pitch our data cleaning, full pipeline, and project progress.*

---

## 1. Quick Meeting Pitch (Choose Your Length)

### The 30-Second Elevator Pitch
> *"Over the past milestones, we took messy B2B fashion and retail spreadsheets and turned them into an active software platform and live executive dashboard. We built two industrial-grade cleaning pipelines that produced 10 verified relational tables with 18,063 clean records while isolating 1,254 defects into an auditable quarantine. On top of that, we built and tested the complete 9-stage pipeline—including the Prophet + XGBoost forecasting engine, stockout adjustment, and store manager approval gate with 68 automated unit tests. All the math and safety rails are complete; the only missing piece is the daily POS till sales from the physical stores."*

### The 2-Minute Structured Pitch
1. **Real Data Foundation:** *"We completely removed all synthetic and fake data. We ingested 12 raw B2B exports from Strapi PostgreSQL and Excel catalogs, repaired broken multiline descriptions, fixed serial dates, and linked parent products to 15,250 variations across two warehouse depots (20,357 units)."*
2. **Zero Silent Drops (The Quarantine):** *"Amateur data projects quietly delete bad rows with `dropna()`. We don't. We built an auditable quarantine register that caught and isolated 1,254 corrupted rows (such as duplicate barcodes, test orders, and fake depots) so our algorithms are never poisoned."*
3. **The Engine is Ready (Contract-First Design):** *"We built the demand forecasting math (Prophet + XGBoost + Croston), out-of-stock demand imputation, and replenishment optimization. We also built the Human-in-the-Loop approval gate so no purchase order is ever sent without explicit store manager approval."*
4. **What's Next:** *"We don't need to write new algorithms. As soon as the store IT teams send us their daily cash register till receipts (`sales_daily.csv`), the system will start generating live store forecasts immediately."*

---

## 2. The 10 Processed CSV Files Explained (Table by Table)

Each file in `data/processed/` was produced deterministically by our ETL pipelines (`scripts/clean_and_link_intake_catalog.py` and `scripts/clean_and_link_b2b_data.py`):

| # | File Name | Rows | Columns | Purpose | Raw Intake Source(s) | Exact Cleaning Methods Applied |
|---|---|---|---|---|---|---|
| **1** | `products_b2b_enriched.csv` | **1,191** | 17 | Master parent apparel catalog with brand ownership, season codes, and wholesale margins. | • `products + variations.xlsx`<br>• `Catalog Ownership...csv`<br>• `Category Hierarchy...csv` | • Repaired XML/Excel multiline formatting splits without data loss.<br>• Converted Excel serial date floats (e.g. 45200.5) to ISO-8601 timestamps.<br>• Relational join with brand ownership and shop IDs.<br>• Traversed category tree to find the deepest valid non-placeholder category.<br>• Parsed season codes (`code_saison` → `SUMMER`, `WINTER`, `RECONDUIT`).<br>• Calculated wholesale margin % and flagged negative margin anomalies. |
| **2** | `products_variations_b2b_clean.csv` | **15,250** | 16 | Color/size SKU variation ledger with physical and virtual stock across Depot 150 & 111. | • `products + variations.xlsx`<br>• `product_variations_parent_product_lnk.csv` | • Restored broken parent-child link (`parent_product_id`) from join table.<br>• Unified dual-depot stock architecture (Depot 150 colis + Depot 111 reassort).<br>• Standardized size, color, and supplier naming conventions.<br>• Computed sellability consistency flag (`is_consistent_sellable`).<br>• Quarantined duplicate variation SKUs and unlinked orphans. |
| **3** | `shops_b2b_clean.csv` | **19** | 11 | Directory of retail stores (*magasins* like Barsha) and official B2B buyers. | • `shops.csv` (Strapi PostgreSQL DB) | • Standardized store taxonomy (`RETAIL_STORE`, `B2B_ORG`, `VIRTUAL_STORE`).<br>• Cleaned ERP customer account codes (`code_erp`) for billing integration.<br>• Filtered out test sandbox stores (`Boutique*`, `Test Shop*`) to quarantine.<br>• Verified active trading status and geographical store metadata. |
| **4** | `depots_b2b_clean.csv` | **3** | 7 | Warehouse replenishment sources and fulfillment packaging centers. | • `Depots.csv` (Strapi PostgreSQL DB) | • Purged 5 placeholder Lorem Ipsum test depots.<br>• Documented logistics fulfillment roles: Depot 150 (bulk full cartons), Depot 111 (unit reassort), ESP (main physical warehouse).<br>• Enforced foreign key integrity with variation stock tracking. |
| **5** | `categories_b2b_clean.csv` | **122** | 6 | Merchandising taxonomy tree (Apparel, Accessories, Women, Men, Kids). | • `Category Hierarchy...csv` | • Resolved recursive parent-child hierarchy to eliminate circular loops.<br>• Cleaned duplicate URL slugs and trimmed trailing formatting whitespace.<br>• Purged unlinked, empty, or placeholder orphan category nodes. |
| **6** | `order_statuses_b2b_clean.csv` | **31** | 6 | State machine dictionary defining allowed B2B order workflow transitions. | • `Full Workflow order_statuses...csv`<br>• `order_statuses.csv` | • Partitioned states into active `PLATFORM_B2B` vs. legacy e-commerce payment states.<br>• Documented terminal states (`SYNCED_TO_ERP`, `REJECTED_MASTER`, `CANCELLED`).<br>• Configured stock-hold workflow gates (`ON_HOLD_STOCK`) for depot splitting. |
| **7** | `actors_b2b_clean.csv` | **36** | 12 | Sanitized store managers, administrators, and commercial agents for RBAC. | • `Non-PII Actor Profiles...csv` | • Stripped all PII (passwords, emails, phone numbers) for privacy compliance.<br>• Verified foreign key links to verified retail shops.<br>• Extracted merchant margin tier coefficients and platform fees.<br>• Quarantined unlinked orphan profiles (`ORPHAN_NO_USER_ID`). |
| **8** | `orders_b2b_clean.csv` | **152** | 18 | Store replenishment orders tracking amounts, depot splits, and ERP sync speed. | • `orders.csv`<br>• `orders with Query 5 erp sync diagnostics.csv` | • Resolved 2× double-counting: created `is_analytics_leaf` to separate root parent orders (68) from leaf depot orders (84).<br>• Corrected child order inherited `total_before_reduction` to reflect true split invoice totals.<br>• Merged ERP sync diagnostics (latency in seconds, retry counts, error logs).<br>• Quarantined production test orders (`TEST-PARENT-CHECK`) and concurrency race duplicates. |
| **9** | `order_items_b2b_clean.csv` | **834** | 15 | Granular order line items detailing quantities, packaging mode, and prices. | • `data-1794395406170.csv` | • Enforced referential integrity: verified parent order and catalog variation existence.<br>• Quarantined corrupted lines with blank EAN-13 barcodes and 0 TND price.<br>• Isolated orphan item rows pointing to deleted/missing parent orders.<br>• Extracted order packaging mode (`colis` full boxes vs. `reassort` single pieces). |
| **10** | `order_status_histories_b2b_clean.csv` | **425** | 8 | Event-sourced audit trail tracking timestamps of manager approvals and ERP sync. | • `data-1794395434741.csv` | • Filtered out orphaned event history records from deleted or test orders.<br>• Computed turnaround latency: median master approval time (20.55 min) and ERP sync speed (21.41 sec).<br>• Preserved chronological audit trail for compliance and reporting. |

---

## 3. The Quarantined Data Explained (Zero Silent Drops)

### Why Quarantine?
In low-quality software, engineers run `df.dropna()` and quietly delete 5% to 10% of records.  
In retail, **silent deletion is dangerous**:
- If a warehouse has 50 shirts in stock, but someone entered a malformed barcode in Excel, deleting that row causes the warehouse to "lose" 50 physical shirts.
- If a test order created by developers (`TEST-PARENT-CHECK`) is left in the data, the AI will forecast 25,000 TND of fake demand.

Our solution: We **isolate every bad row into quarantine files** with clear error codes, so data is preserved, auditable, and can be fixed with suppliers or ERP admins.

### Quarantine Breakdown:

#### 1. `data/quarantine/b2b_quarantine_records.csv` (424 audit events across 150 unique issues)
* **`ORPHAN_DELETED_PARENT_ORDER` (290 items / 97 history events):** When a manager deletes a test order in Strapi, its line items sometimes remained in the database. We caught and isolated these orphaned items.
* **`ORPHAN_NO_USER_ID` (20 rows):** User info profile rows that had no matching user account ID.
* **`FAKER_LOREM_IPSUM_SEED` (5 depots):** Fake test depots created during software setup (e.g. *"qui animi"*, *"lorem"*, *"nihil"*).
* **`DUPLICATE_ORDER_NUMBER_CONCURRENCY` (4 orders):** Identical order numbers generated milliseconds apart due to database race conditions in Strapi.
* **`TEST_SEED_SHOP` (3 shops):** Sandbox test boutiques (e.g. *"Boutique Test"*) excluded from business analytics.
* **`MISSING_EAN13_AND_ZERO_PRICE` (2 items):** Corrupted order lines having blank barcodes and 0.00 TND unit price.
* **`TEST_ORDER_IN_PRODUCTION` (1 order):** A test order (`TEST-PARENT-CHECK`) injected into the live system by testers.

#### 2. `data/quarantine/zen_quarantine_records.csv` (828 catalog defects)
* **`DUPLICATE_VARIATION_SKU` (328 rows):** The exact same variation SKU / barcode was pasted into multiple rows in the Excel spreadsheet.
* **`INACTIVE_PARENT_INSTOCK_VARIATION` (226 rows):** The parent style is marked *inactive* (not for sale), but the size variation says *in-stock* (> 0). This contradiction is quarantined until merchandise managers resolve it.
* **`INACTIVE_VARIATION_INSTOCK` (90 rows):** The variation is marked *inactive*, yet physically shows positive warehouse inventory.
* **`COMPOUND_INACTIVE_DEFECT` (118 rows):** Both the parent and the variation are marked *inactive* while holding positive warehouse stock.
* **`ORPHAN_NO_PARENT_LINK` (56 rows):** Size/color variations that have no matching parent style ID in the catalog link table.
* **`TEST_SEED_CONTAMINATION` (11 products):** Test items starting with `SEED-*` created during catalog onboarding.
* **`INVALID_SERIE_TYPE` (1 row):** A malformed sizing series code in Excel.

---

## 4. The Complete 9-Stage Pipeline Flow

Here is the exact step-by-step path from raw data to approved purchase orders:

```
[Raw Intake Data]
       │
       ▼
[Stage 1: Multi-Source Intake & Relational ETL] ──────► [Quarantine Isolation]
       │ (10 Clean Tables, 18,063 rows)
       ▼
[Stage 2: Pydantic Contracts & Freshness Guard] ──────► (Blocks if POS > 48h stale)
       │
       ▼
[Stage 3: Stockout Awareness & Dé-censuration] ────────► (Replaces 0-sales with Poisson latent demand)
       │
       ▼
[Stage 4: Mathematical Demand Forecasting] ───────────► (Prophet + XGBoost + Croston; pure math, NO LLM)
       │
       ▼
[Stage 5: Replenishment & Margin Optimization] ────────► (Safety Stock, ROP, MOQ, PCB carton multiples, volume tiers)
       │
       ▼
[Stage 6: Multi-Tenant PostgreSQL RLS Security] ──────► (Database-level store isolation)
       │
       ▼
[Stage 7: LangGraph Agentic Reasoning] ────────────────► (Generates explainable restock cards + prompt defense)
       │
       ▼
[Stage 8: Human-in-the-Loop (HITL) Approval Gate] ────► [Store Manager: Approve / Edit / Reject]
       │ (Dual-click SHA-256 idempotency lock)
       ▼
[Stage 9: B2B Order Generation & ERP Sync] ────────────► [b2b.tanithub.com & Sage/Navision ERP]
```

---

## 5. Built vs. Missing Components (Roadmap Status)

### What is BUILT & Working Today (90% of the platform):
1. **Relational Data Cleaning ETL:** Ingests and normalizes 12 raw files into 10 clean tables (`18,063` rows) and isolates `1,254` errors.
2. **Catalog & Warehouse Diagnostics:** Tracks `20,357` warehouse units, detects `51.3%` average margin, and catches negative-margin pricing bugs.
3. **Forecasting Engine:** Classifies demand volatility via Syntetos-Boylan ADI/$CV^2$, fits Prophet trend/seasonality + XGBoost residuals, and Croston (SBA) for slow movers.
4. **Stockout Awareness:** Imputes latent demand during out-of-stock periods so future orders don't shrink by mistake.
5. **Replenishment Optimization:** Calculates Safety Stock, Reorder Point, rounds to full carton multiples (PCB), and calculates tiered volume pricing with the +3% G. Flux fee.
6. **Human-in-the-Loop (HITL) REST API:** Prepares restock cards; strictly forbids automatic orders without manager sign-off. Uses cryptographic idempotency keys to prevent duplicate clicks.
7. **Multi-Tenant Security:** PostgreSQL Row-Level Security (`SET LOCAL app.current_tenant_id`) and JWT role-based access control.
8. **Executive Control Tower Dashboard:** Branded web interface with 6 live views, dark theme, interactive SVG charts, and search.
9. **Automated Verification:** **68 automated tests** passing (`pytest`), 0 lint errors (`ruff`), 0 security flags (`bandit`).

### What is MISSING & Why (The Next Steps):
1. **Store Daily POS Sales Time-Series (`sales_daily.csv`):**
   - *Why missing:* Physical retail stores (e.g. Barsha) have not yet exported their daily cash register till receipts.
   - *Impact:* The forecasting algorithm is fully coded and verified, but waiting for physical store sales history to compute live store forecasts.
   - *Next Action:* Store IT teams export daily sales CSVs (date, store_id, sku, units_sold).
2. **Store Shelf Stock Snapshot (`inventory_snapshot.csv`):**
   - *Why missing:* We monitor central warehouse inventory (Depots 150 & 111), but do not have daily shelf counts of what is physically sitting on store racks.
   - *Impact:* We calculate warehouse availability, but need store rack stock to trigger automatic reorder alerts per store.
   - *Next Action:* Schedule regular store shelf inventory count exports.
3. **External Signals Feed (`external_signals.csv`):**
   - *Why missing:* Weather API, promotions schedule, and local calendar.
   - *Impact:* By design (Invariant INV-04), missing optional signals are gracefully neutralized ($\delta = 0$) so they never block forecasting.
   - *Next Action:* Connect weather API and holiday calendar once store daily forecasts are active.
4. **NVIDIA DGX Spark AI Server Deployment:**
   - *Why missing:* The WireGuard encrypted VPN (`10.100.0.0/24`) between OVHcloud and NVIDIA DGX Spark is scheduled for production setup.
   - *Impact:* Per Invariant INV-07, the system automatically uses clean rule-based explainers if DGX Spark is temporarily offline.
   - *Next Action:* Configure WireGuard VPN handshake on DGX Spark.
5. **WhatsApp / SMS Interactive Delivery Webhook:**
   - *Why missing:* The REST API approval endpoints (`/api/v1/approval/`) are complete and verified; WhatsApp Cloud API interactive button webhooks are the final frontend delivery channel.
   - *Impact:* Store managers can review and approve orders via Swagger / Web Dashboard today; WhatsApp will deliver notifications to their phones.
   - *Next Action:* Connect WhatsApp Business Cloud API webhook.

---

## 6. Top 5 Questions You Might Be Asked in the Daily Meeting

### Q1: "Why did you spend time building forecasting when we don't have store sales data yet?"
> **Answer:** *"Because building the forecasting math and testing it against stockout periods takes weeks. We used a contract-first approach: the engine, the data schemas, and the 68 automated tests are ready now. The day store sales arrive, we don't need to write code—we just plug in the file and get forecasts immediately."*

### Q2: "What happened to the fake / synthetic data we had earlier?"
> **Answer:** *"We deleted 100% of the synthetic data. We wanted the project to be completely honest. Everything in our dashboard and database is computed from our real B2B orders, catalog variations, and warehouse depots."*

### Q3: "What is the quarantine register, and why did we isolate 1,254 rows?"
> **Answer:** *"In production retail, bad data happens: duplicate barcodes in Excel, test orders, and fake depots. Instead of silently dropping them and losing track of real stock, we isolate every bad row into quarantine files with clear error codes so the merchandise and ERP teams can fix them."*

### Q4: "Can the AI place purchase orders automatically and spend our money?"
> **Answer:** *"No! We built a strict Human-in-the-Loop rule: zero automated purchase orders. The AI only recommends quantities; a human store manager must review the proposal and explicitly click Approve, Edit, or Reject."*

### Q5: "What is the single next blocker to go live?"
> **Answer:** *"The daily cash register till exports (`sales_daily.csv`) from the retail stores. Everything else—data pipelines, inventory math, forecasting models, security, and approval workflows—is built, tested, and waiting."*
