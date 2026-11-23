# Step 1 - Requirements and Decision Baseline

> **Status:** `[CONFIRMED]` Step 1 accepted by the Project Owner on 2026-11-23  
> **Prepared:** 2026-11-23  
> **Scope:** TanitHub x Tanit-Sense retailer-store v1  
> **Implementation gate:** Step 2 is ready to begin. BI-dependent decisions remain provisional until the BI alignment meeting.

The concise completion record is maintained in [Implementation Step Summaries](IMPLEMENTATION_STEP_SUMMARIES.md).

## 1. What we are defining

This step establishes the current product boundary, known facts, unresolved questions, and acceptance criteria for Tanit-Sense after reviewing the Business Intelligence department's ZEN solution documents.

The BI documents are evidence about a proposed internal solution. Their technical recommendations and future assumptions do not override accepted Tanit-Sense ADRs or the Project Owner's decisions.

### Evidence reviewed

1. **Agent IA Performance Retail ZEN** - 26-page executive presentation, dated 2026-10-02.
2. **Cahier des charges - Agent IA de Performance Retail ZEN** - 7-page internal specification, authored by Ahmed Charfeddine and Ons Abid, dated 2026-10-02.
3. Accepted Tanit-Sense ADR-0008 through ADR-0010 and the project operating constitution.

## 2. Current product statement

`[CONFIRMED]` Tanit-Sense is TanitHub's retailer-store market-intelligence and decision-support layer. It consumes governed BI results when available, combines them with TanitHub-owned store context and approved external evidence through deterministic logic, explains the result, qualifies alerts, and prepares a manager-reviewed replenishment cart.

It does not require direct ERP, POS, OLAP, or BI SQL Server access.

## 3. What the BI solution documents establish

### 3.1 Confirmed contents of the documents

- The ZEN project is carried by the Business Intelligence department.
- It assumes access to sales, stock, purchases, deliveries, objectives, margin, discount, and product-reference information in SQL Server.
- Its target grain is as detailed as day x store x model x size x color.
- It proposes deterministic SQL/Python calculations. The LLM understands questions, invokes bounded tools, and explains results; it does not calculate figures itself.
- It covers KPI comparison, revenue variance decomposition, trends, anomalies, lost-sales estimates, scenarios, alerts, dashboards, and conversational analysis.
- It preserves human authority: no autonomous order, transfer, or price action in v1.
- Its critical data prerequisites include long sales history and daily historical stock.
- Its written specification places fine article-demand forecasting for automated purchasing outside v1 as a later evolution.
- Its presentation includes forecasting and purchase assistance in a later anticipation phase.
- External data such as weather and traffic is described as a later evolution, not initial scope.
- The documents contain placeholders and hypotheses that still require business, DSI, and management validation.

### 3.2 Proposed technologies are not Tanit-Sense requirements

The BI documents recommend SQL Server, SSIS, n8n, Python, FastAPI, Claude, Supabase/pgvector, Power BI, and Langfuse. These are BI-solution proposals. Tanit-Sense must not adopt them automatically or treat them as an approved integration contract.

## 4. Proposed responsibility boundary

| Capability | BI department solution | Tanit-Sense | Status |
|---|---|---|---|
| Historical sales and daily stock access | Owns or accesses the enterprise data | Does not require access | `[CONFIRMED]` |
| KPI definitions and enterprise reconciliation | Calculates and validates against internal sources | Consumes governed results where needed | `[PROPOSED]` |
| Quantitative BI forecast or projection | Produces when available | Validates and treats as a baseline input | `[CONFIRMED]` architecture; output details `[TO VALIDATE]` |
| Internal anomaly and lost-sales calculations | May calculate from sales/stock history | May consume typed results, without recreating hidden raw-data logic | `[PROPOSED]` |
| Store profile and manager preferences | Not the authoritative owner | Captured through TanitHub; preferences remain constraints, not demand | `[CONFIRMED]` |
| Weather, web trends, events, social and influencer evidence | Later evolution in BI documents | Primary Tanit-Sense differentiator | `[CONFIRMED]` direction |
| Hybrid adjustment and contribution ledger | Does not define the Tanit-Sense layer | Deterministic Tanit-Sense responsibility | `[CONFIRMED]` architecture; method `[OPEN]` |
| Human-readable explanation | BI solution also proposes an agent | Tanit-Sense explains only verified inputs in the manager workflow | Boundary `[TO VALIDATE]` |
| Dashboards and conversational analytics | BI solution proposes Power BI/chat | Tanit-Sense provides the TanitHub store-manager experience | Boundary `[TO VALIDATE]` |
| Alerts | BI solution proposes internal alerts | Tanit-Sense qualifies store-facing market, forecast, constraint, and cart alerts | Boundary `[TO VALIDATE]` |
| Replenishment proposal | BI solution may simulate scenarios | Tanit-Sense applies TanitHub constraints and prepares a reviewable cart | `[PROPOSED]` boundary |
| Purchasing | No autonomous action | Explicit authenticated manager approval remains mandatory | `[CONFIRMED]` |

## 5. Product requirements baseline

### 5.1 Primary user

`[CONFIRMED]` Version 1 targets a retailer-store manager or store responsible. Other BI audiences in the ZEN documents - DG, control, buying, merchandising, supply, and network management - are not automatically Tanit-Sense v1 personas.

### 5.2 Core manager journeys

1. Join TanitHub or select an authorized store.
2. Provide store characteristics, local context, preferences, and operating constraints.
3. See whether a valid BI result exists and when it was generated.
4. View the BI baseline, Tanit-Sense adjustment, final result, uncertainty, evidence, and limitations as distinct layers.
5. Inspect relevant external market evidence and freshness.
6. Receive grouped, prioritized, tenant-scoped alerts.
7. Review, edit, accept, override, reject, or remove cart lines.
8. Provide an override reason and explicitly approve any later purchasing handoff.
9. Provide feedback that can be evaluated by Tanit-Sense and shared with BI through a future governed contract.

### 5.3 Required system states

- `SIMULATED`
- `BI_AVAILABLE`
- `BI_UNAVAILABLE`
- `COLD_START`
- `STALE`
- `CONFLICTING_EVIDENCE`
- `INSUFFICIENT_EVIDENCE`
- `LLM_OFFLINE`
- `PENDING_MANAGER_REVIEW`

### 5.4 Quantitative and generative boundary

- Deterministic services own forecasts, projections, adjustments, confidence intervals, attribution values, constraints, quantities, prices, and cart totals.
- The LLM receives typed facts and may summarize, contextualize, compare, or explain them.
- The LLM cannot invent missing BI results or replace an unavailable quantitative input.
- Store preferences personalize objectives and review behavior; they are never labeled as observed demand.

### 5.5 Data and provenance requirements

Every consumed result must identify:

- Tenant and authorized store
- SKU, model, category, or other declared grain
- Unit and currency semantics
- Forecast or analysis horizon
- Generation time and source-data cutoff
- Source and model/rule version
- Point value and, when available, quantiles or interval
- Confidence or calibration definition
- Cold-start status
- Feature families already used
- Freshness and limitation flags

## 6. Explicit non-goals for the current implementation stage

- Direct SQL Server, POS, ERP, OLAP, or raw-ticket access
- Training a production forecast model without appropriate labels
- Proving accuracy with synthetic fixtures
- Rebuilding ZEN's internal KPI warehouse
- Assuming that `zen_previsions`, `zen_anomalies`, or other proposed tables already exist
- Autonomous ordering, stock transfer, price change, or promotion execution
- Treating the BI documents' proposed vendors as accepted Tanit-Sense dependencies

## 7. Decision register

| ID | Classification | Decision or question | Owner / validator | State |
|---|---|---|---|---|
| DEC-01 | `[CONFIRMED]` | Tanit-Sense has no direct ERP/POS dependency. | Project Owner | Accepted in ADR-0008 |
| DEC-02 | `[CONFIRMED]` | BI owns access to enterprise history and quantitative BI work. | Project Owner / BI | Active |
| DEC-03 | `[CONFIRMED]` | Numerical calculations stay outside LLMs. | Project Owner | Active |
| DEC-04 | `[CONFIRMED]` | Purchasing requires explicit authenticated human approval. | Project Owner | Active |
| DEC-05 | `[CONFIRMED]` | External moving-market evidence is a central Tanit-Sense differentiator. | Project Owner | Active |
| DEC-06 | `[PROPOSED]` | BI results reach Tanit-Sense through a versioned export/API contract, not shared unrestricted database access. | Project Owner + BI + DSI | Review required |
| DEC-07 | `[PROPOSED]` | BI owns internal historical KPI/forecast truth; Tanit-Sense owns store-facing contextual fusion and action workflow. | Project Owner + BI | Review required |
| DEC-08 | `[TO VALIDATE]` | The BI team will provide a forecast usable as a store/SKU or declared-category baseline. | BI | Unknown |
| DEC-09 | `[OPEN]` | The exact boundary between the BI conversational agent/dashboard/alerts and Tanit-Sense UX. | Project Owner + BI | Meeting required |
| DEC-10 | `[OPEN]` | Whether BI outputs include quantiles, confidence, feature attribution, or only point values. | BI | Meeting required |
| DEC-11 | `[OPEN]` | Whether the BI result already uses weather, seasonality, campaigns, or other feature families. | BI | Meeting required |
| DEC-12 | `[OPEN]` | Whether new stores receive a BI cold-start output, a cohort prior, or no forecast. | BI | Meeting required |

## 8. Questions for the BI alignment meeting

### Output and maturity

1. Is fine demand forecasting currently committed, experimental, or only a later roadmap item?
2. Which result tables, files, APIs, or reports exist today rather than being proposed?
3. What is the forecast grain: store x SKU, model, category, size/color, or another level?
4. What horizons and refresh cadence will be available?
5. Are P50/P80/P90 or prediction intervals available?
6. How is confidence defined and calibrated?
7. What backtesting metrics and cutoff rules are used?

### Contract and delivery

8. How will Tanit-Sense receive results without direct SQL Server access: file, API, event, or another approved mechanism?
9. What stable tenant, store, product, model, category, size, and color identifiers will be included?
10. What are the units, currency, timezone, and generated/data-cutoff timestamps?
11. What version identifies the model, rules, features, and schema?
12. What is the freshness SLA and missing-delivery behavior?
13. Can partial store/SKU failures be reported without failing the entire delivery?

### Evidence and overlap

14. Which feature families are already included in BI calculations?
15. Will BI provide driver contribution, anomaly, stockout-risk, lost-sales, or scenario outputs?
16. How does BI distinguish correlation from tested causality in machine-readable results?
17. What should happen for new stores or products with insufficient history?
18. Which team owns store-manager alerts, conversational answers, dashboards, and recommendation wording?
19. Which feedback can Tanit-Sense return to BI, and through what contract?
20. What data is allowed to leave the BI environment, at what aggregation, and under which retention policy?

## 9. Testing and review performed for Step 1

### Consistency checks

- The proposed boundary preserves ADR-0008: no direct ERP/POS dependency.
- It preserves ADR-0009: baseline, adjustment, evidence, uncertainty, and explanations stay distinguishable.
- It preserves ADR-0010: alert fatigue controls and manager approval remain mandatory.
- It agrees with the BI documents that deterministic services calculate and LLMs explain.
- It does not treat placeholders, vendor recommendations, future tables, targets, or timelines as confirmed facts.
- It identifies the contradiction between fine forecasting being outside BI v1 and appearing in a later presentation phase.

### Tests that cannot yet be performed

- BI schema validation
- Real identity mapping
- Forecast accuracy or calibration
- Feature-overlap and double-counting checks
- Freshness/SLA behavior
- Cold-start performance

## 10. Project Owner review outcome

The Project Owner accepted Step 1 as the baseline for continuing the roadmap. The following boundary is approved for contract design while remaining open to later meeting-driven refinement:

1. BI owns or accesses the historical enterprise data and produces governed quantitative results.
2. Tanit-Sense receives BI results through a future contract rather than direct database access.
3. Tanit-Sense owns external-market contextualization and the TanitHub store-manager decision workflow.
4. The BI meeting questions remain active preparation material.
5. Exact responsibility for BI-provided anomalies, lost-sales evidence, dashboards, alerts, and recommendation wording remains `[TO VALIDATE]`.

## 11. Notes, risks, and alerts

### Critical alerts

- **No BI handoff contract exists yet.** Architecture integration cannot be considered implementation-ready.
- **Forecast availability is not confirmed.** The written BI specification places fine demand forecasting outside v1.
- **The BI documents depend on data Tanit-Sense cannot access.** We must consume results, not recreate their pipeline.
- **Major functional overlap exists.** Both initiatives mention conversational analytics, dashboards, alerts, explanations, scenarios, and recommendations.
- **Double counting is a material risk.** Tanit-Sense cannot adjust BI results with external evidence until BI discloses included feature families.

### Non-blocking notes

- The existing Tanit-Sense UX POC can continue using explicit simulated contract fixtures.
- External-signal ingestion, provenance, manager onboarding, cold-start UX, and contract validation can progress before real BI results arrive.
- Real forecast accuracy and business-value claims remain blocked until governed outcomes exist.

## 12. Preparation for Step 2

Step 2 will define versioned contracts for:

1. BI result delivery
2. Store profile and manager preferences
3. Platform signals
4. External market evidence
5. Hybrid result and contribution ledger
6. XAI explanation facts
7. Alerts
8. Cart recommendations
9. Manager feedback

Step 2 should begin with a simulated BI result contract containing explicit optional fields and `TO_VALIDATE` markers. It must remain replaceable when the BI team answers the alignment questions.

## Step 1 exit gate

Step 1 exit results:

- [x] The Project Owner approved this baseline.
- [x] The responsibility boundary was accepted as provisional.
- [x] Open BI questions were recorded for the next meeting.
- [x] BI placeholders and hypotheses remain unconfirmed.
- [x] Step 2 contract work may begin.

