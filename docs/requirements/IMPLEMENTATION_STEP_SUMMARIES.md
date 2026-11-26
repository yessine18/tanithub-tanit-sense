# Implementation Step Summaries

This file contains only short completion summaries. A new section is added after each completed roadmap step.

Each summary records:

- What was done
- What went well
- What went wrong or remains missing
- Notes and feedback
- Alerts
- What comes next

## Step 1 - Requirements and decision baseline

**Status:** Completed and accepted on 2026-11-23

### What was done

- Reviewed the BI department's ZEN specification and presentation.
- Defined the provisional BI-to-Tanit-Sense responsibility boundary.
- Recorded confirmed decisions, open questions, risks, and the questions for the BI meeting.

### What went well

- Both projects keep numerical calculations outside LLMs.
- Both projects require human control over final actions.
- Tanit-Sense can continue with simulated contracts before BI results arrive.

### What went wrong or remains missing

- The BI forecast format, availability, grain, horizon, and delivery method are not confirmed.
- Fine demand forecasting appears to be a later BI phase rather than an available output.
- BI and Tanit-Sense overlap around dashboards, alerts, explanations, and recommendations.

### Notes and feedback

- BI owns historical enterprise-data analysis.
- Tanit-Sense must consume governed BI results without direct SQL Server, ERP, or POS access.
- External moving-market intelligence remains Tanit-Sense's main added value.

### Alerts

- Do not design against proposed BI tables or vendors as if they already exist.
- Do not adjust BI results with external signals until BI discloses which features it already uses.
- Do not claim real forecast accuracy without governed outcomes.

### Next

- Step 2: define versioned contracts for BI results, store profiles, platform signals, external evidence, hybrid/XAI results, alerts, carts, and manager feedback.

## Step 2 - Versioned contracts

**Status:** Completed and accepted on 2026-11-23

### What was done

- Defined strict v1.0 contracts for BI results, store profiles, platform signals, external evidence, hybrid/XAI results, alerts, carts, and manager feedback.
- Added validation for tenant scope, timestamps, provenance, uncertainty, MOQ/pack rules, overrides, and manager approval.
- Updated the simulated agent flow and tests to use the contracts.

### What went well

- Reused the existing project structure without adding live integrations or database migrations.
- Linting, formatting, static typing, and the full test suite passed.

### What went wrong or remains missing

- BI transport, grain, horizons, quantiles, confidence meaning, feature families, and freshness SLA remain unconfirmed.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- LLMs remain outside all numerical calculations.
- Store preferences remain constraints, not demand evidence.
- Cart approval requires an authenticated manager and preserves overrides.

### Alerts

- Contract v1.0 remains proposed until owner review and the BI meeting.
- Production persistence, migrations, and integrations are intentionally excluded from this step.

### Next

- Step 3: build controlled simulation datasets for normal, cold-start, stale, missing-BI, and conflicting-evidence scenarios.

## Step 3 - Controlled simulation scenarios

**Status:** Completed and accepted on 2026-11-23

### What was done

- Added six deterministic scenarios: normal, BI cold start, missing BI with platform fallback, stale BI, conflicting evidence, and no usable evidence.
- Added strict scenario validation and expected workflow results.
- Tested forecast states, intervals, cart permission, pack constraints, limitations, and zero-order blocking.

### What went well

- All scenarios passed through the real deterministic orchestration path.
- Linting, formatting, static typing, and the full test suite passed.
- The protected `data/` folder was not used or modified.

### What went wrong or remains missing

- These fixtures test behavior only; they cannot measure forecasting accuracy.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- Missing BI can use an approved platform fallback with visible `COLD_START` status.
- Stale, conflicting, and insufficient evidence block cart preparation and return zero quantities.
- LLM access is offline in tests and never supplies numerical values.

### Alerts

- Simulated outputs must remain labelled synthetic.
- Scenario values will need mapping if the BI contract changes after the meeting.

### Next

- Step 4: connect these controlled scenarios to the store-manager UX states and collect feedback.

## Step 4 - Store-manager UX states

**Status:** Completed and accepted on 2026-11-23

### What was done

- Added a dashboard switch for all six controlled scenarios.
- Displayed the active state, source, limitations, confidence, and cart policy across the workspace.
- Blocked carts and disabled approval for stale, conflicting, and insufficient evidence.

### What went well

- Ready, cold-start, and blocked states were verified in the live local POC.
- Scenario IDs are automatically checked against the Step 3 dataset.
- JavaScript syntax, linting, formatting, typing, and the full test suite passed.

### What went wrong or remains missing

- The POC does not persist manager actions after the browser session.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- State, source, and cart availability are communicated with text as well as color.
- Blocked states show evidence and limitations but never generate approvable quantities.
- Human line review and explicit final approval remain mandatory.

### Alerts

- All forecasts, explanations, and carts remain simulations.
- Real price, stock, delivery, and authorization checks are not connected yet.

### Next

- Step 5: collect structured manager feedback and define UX acceptance results for each scenario.

## Step 5 - Manager feedback and UX acceptance

**Status:** Completed and accepted on 2026-11-23

### What was done

- Added structured feedback for state, source, allowed action, explanation helpfulness, ease, and comments.
- Added deterministic per-scenario and overall UX acceptance results.
- Added a POC feedback page with progress for all six scenarios.

### What went well

- Live testing confirmed that saving feedback updates progress and does not change cart quantities.
- Contract, dashboard, JavaScript, linting, formatting, typing, and full-suite tests passed.
- Feedback explicitly cannot become demand evidence or purchase approval.

### What went wrong or remains missing

- An initial browser cache mismatch and late navigation binding were found and fixed.
- Feedback is temporary and disappears when the browser session ends.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- The proposed pass rule requires clear state, source, action, and ratings of at least 3/5.
- All six scenarios must pass before the result becomes ready for owner review.
- This rule measures UX clarity only, not forecasting accuracy.

### Alerts

- Production feedback will require authentication, tenant scope, consent, retention, and audit storage.
- Do not train forecasts directly from UX feedback.

### Next

- Step 6: define the simulated alert lifecycle and manager actions using the same controlled scenarios.

## Step 6 - Simulated alert lifecycle

**Status:** Completed and accepted on 2026-11-23

### What was done

- Added deterministic alert priority, tenant/store deduplication, lifecycle transitions, and audit history.
- Added manager actions for acknowledgment, 24-hour snooze, resume, and resolution.
- Added alert filters, grouped-event counts, recommended actions, and visible lifecycle history.

### What went well

- The full acknowledge, snooze, resume, and resolve sequence passed live UX testing.
- Snoozing suppressed delivery without deleting the condition.
- Linting, formatting, typing, JavaScript checks, and the full test suite passed.

### What went wrong or remains missing

- Alert actions and audit history disappear when the browser session ends.
- Real notification channels, escalation, cooldown persistence, and authorization are not connected.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- Repeated events are grouped into one manager task.
- Resolved alerts leave the action-required count but remain visible in history.
- Alert priority is deterministic and never calculated by an LLM.

### Alerts

- Production alert actions require authenticated tenant actors and durable audit storage.
- Alert actions cannot change forecast quantities or approve purchasing.

### Next

- Step 7: implement the deterministic hybrid decision slice using the controlled contracts and scenarios.

## Step 7 - Deterministic hybrid decision slice

**Status:** Completed and accepted on 2026-11-23

### What was done

- Extracted BI/platform fusion into a reusable deterministic module.
- Added explicit forecast states, provenance, confidence, anomaly flags, and feature-overlap controls.
- Connected the module to a dedicated orchestration node and tested all controlled scenarios.

### What went well

- Missing, stale, conflicting, cold-start, and normal paths remain explicit.
- Disclosed overlapping evidence is excluded by default instead of being counted twice.
- Targeted tests, linting, formatting, typing, and the full test suite passed.

### What went wrong or remains missing

- Real BI feature families, confidence meaning, freshness rules, and signal treatment are not confirmed.
- Undisclosed driver families can only be flagged; overlap cannot yet be verified.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- Quantities remain deterministic and are never produced by the LLM.
- Missing BI can use only an approved numerical platform fallback, visibly marked `COLD_START`.
- Simulated results validate behavior, not forecast accuracy.

### Alerts

- Overlap policies require BI and model-owner validation before production use.
- Do not connect live signals until provenance, units, freshness, and tenant scope are governed.

### Next

- Step 8: expose the deterministic evidence through the simulated XAI explanation layer and verify numerical consistency.

## Step 8 - Simulated XAI explanation layer

**Status:** Completed and accepted on 2026-11-23

### What was done

- Added a deterministic XAI artifact with interval, confidence, drivers, anomalies, sources, freshness, and limitations.
- Added a dedicated XAI orchestration node and explanation provenance in the POC.
- Added a guard that rejects simulated LLM explanations containing unverified numbers.

### What went well

- Forecast and explanation numbers are generated from the same governed evidence.
- Invalid or unavailable LLM output safely uses the deterministic template.
- All six controlled scenarios and the full quality suite passed.

### What went wrong or remains missing

- Explanations remain simulated; no DGX or production narrative service is connected.
- Real BI freshness, feature attribution, and evidence-reference formats remain unconfirmed.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- The explanation summarizes numbers but cannot calculate or change them.
- Positive and opposing drivers remain separate and retain evidence references.
- Synthetic explanations test clarity, not forecasting accuracy.

### Alerts

- Production LLM output still requires prompt-injection testing, monitoring, and durable audit logs.
- Avoid causal language unless future evidence supports a causal claim.

### Next

- Step 9: connect the deterministic decision and XAI artifacts to the simulated cart review and override workflow.

## Step 9 - Simulated cart review and override

**Status:** Completed and accepted on 2026-11-23

### What was done

- Added structured accept, edit, override, reject, remove, restore, and final-review behavior.
- Preserved original quantities and added append-only simulated review history.
- Added structured reasons and final approval gates for every cart line.

### What went well

- MOQ and pack constraints remain deterministic after quantity edits.
- The cart now shows confidence, operational assumptions, reviewed counts, and excluded lines.
- Contract, dashboard, syntax, typing, linting, and full-suite tests passed.

### What went wrong or remains missing

- Cart actions and audit history disappear when the browser session ends.
- Supplier availability, delivery, price freshness, budgets, authentication, and B2B submission remain simulated.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- Changed quantities must be recorded as overrides, not silently accepted.
- Rejected and removed lines preserve the original proposal and approve zero units.
- Final POC approval creates no order or idempotency key.

### Alerts

- Production approval requires atomic revalidation and authenticated purchaser authorization.
- Browser-session audit history is not a production immutable audit log.

### Next

- Step 10: define and test the contract slice for future BI results and production persistence adapters without connecting live systems.

## Step 10 - BI intake and persistence contract slice

**Status:** Completed and accepted on 2026-11-23

### What was done

- Added transport-neutral BI batch contracts, per-record validation, quarantine outcomes, and SHA-256 deduplication.
- Added tenant-explicit persistence ports with in-memory test adapters only.
- Added visible stale quality, duplicate-record detection, and explicit reprocessing behavior.

### What went well

- One invalid BI row no longer blocks unrelated valid rows in the new contract path.
- Cross-tenant records and future cutoffs are blocked with stable error codes.
- Contract, linting, formatting, typing, and full-suite tests passed.

### What went wrong or remains missing

- BI transport, delivery schedule, final schema, confidence meaning, and feature disclosure remain unconfirmed.
- PostgreSQL, quarantine storage, atomic persistence, retention, and monitoring are not implemented.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- Stale BI results remain visible as stale instead of being silently discarded.
- Duplicate batches are skipped for 24 hours unless explicit reprocessing is requested.
- In-memory repositories are contract tests, not production persistence.

### Alerts

- Do not build a mandatory CSV or API transport until the BI delivery method is confirmed.
- Production persistence requires RLS, transactions, durable watermarks, and quarantine auditability.

### Next

- Step 11: define the external moving-market evidence adapter contract and simulated freshness/decay behavior.

## Step 11 - External market evidence and decay

**Status:** Completed and accepted on 2026-11-23

### What was done

- Added simulated provider contracts for weather, trends, social, events, and influencer evidence.
- Added deterministic freshness, decay, confidence weighting, provenance, and conflict detection.
- Added moving-market freshness and provenance details to the POC evidence view.

### What went well

- Future, active, expired, undisclosed, and conflicting evidence remain explicit.
- Tenant, store, geography, entity, source, and feature-family boundaries are preserved.
- Contract, dashboard, syntax, linting, formatting, typing, and full-suite tests passed.

### What went wrong or remains missing

- No live weather, web-trend, social-media, event, or influencer provider is connected.
- Provider selection, licensing, refresh schedules, decay policies, and confidence calibration remain unconfirmed.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- Market evidence remains normalized evidence and does not directly create forecast units.
- Missing or expired signals are omitted or disclosed; an LLM cannot replace them.
- Opposing active signals are flagged instead of silently averaged.

### Alerts

- Live providers require licensing, privacy, prompt-injection, provenance, and outage review.
- Signal-to-unit translation requires a separately approved deterministic model and evaluation plan.

### Next

- Step 12: define deterministic market-feature fusion inputs and evaluation metrics without training on unavailable historical sales.

## Step 12 - Market features and proxy evaluation

**Status:** Completed and accepted on 2026-11-24

### What was done

- Added unit-free deterministic market feature vectors grouped by governed feature family.
- Added readiness and snapshot-stability proxy metrics for use without sales labels.
- Blocked governed accuracy evaluation when outcomes are missing or synthetic.

### What went well

- Available, missing, and conflicting feature families remain distinct.
- Tenant, store, entity, provenance, freshness, and source versions stay attached.
- Contract, dashboard, syntax, linting, formatting, typing, and full-suite tests passed.

### What went wrong or remains missing

- No historical sales outcomes or BI result history exists for accuracy evaluation.
- No market-feature-to-demand-unit model is trained or approved.
- The live PostgreSQL RLS test was skipped because no local database was available.

### Notes and feedback

- Readiness and stability are proxy metrics, not forecast performance.
- Synthetic evidence can validate workflow behavior but cannot prove improvement.
- Conflicting evidence produces no aggregate feature value.

### Alerts

- Do not report WMAPE, bias, RMSE, calibration, or uplift until governed real outcomes exist.
- Feature-to-unit translation requires a separately approved model, labels, and evaluation design.

### Next

- Step 13: define the future outcome-feedback and evaluation contract for comparing BI baseline and hybrid results when real labels become available.

## Step 13 - Outcome feedback and evaluation contract

**Status:** Completed and accepted on 2026-11-24

### What was done

- Added governed real-outcome and paired BI/hybrid evaluation contracts.
- Added deterministic comparison of separate BI and hybrid accuracy reports.
- Added leakage, finality, synthetic-label, duplicate-label, and tenant-isolation gates.

### What went well

- Both forecasts use the same finalized store-SKU outcome and preserve full provenance.
- Manager feedback remains separate from observed demand.
- The POC clearly states that it is waiting for governed real outcomes.

### What went wrong or remains missing

- No real outcome labels, BI history, cohort policy, or approved minimum sample size exists.
- No live persistence, outcome adapter, or scheduled evaluation job is implemented.

### Notes and feedback

- Metric deltas describe only the evaluated paired sample.
- Model selection and rollout claims remain blocked pending an approved evaluation policy.

### Alerts

- Do not use synthetic or partial outcomes for accuracy claims.
- Do not convert manager feedback or cart overrides into demand labels.

### Next

- Step 14: define the production-ready evaluation policy, cohort coverage, minimum samples, drift checks, and release decision gates.

## Step 14 - Evaluation policy and release gates

**Status:** Completed and accepted on 2026-11-24

### What was done

- Added configurable cohort, sample, freshness, model-version, performance, coverage, drift, and statistical gates.
- Added explicit blocked reason codes and an owner-review eligibility state.
- Added a visible blocked release-gate state to the POC.

### What went well

- Missing, stale, duplicate, future, cross-tenant, or failed evidence closes the gate.
- Passing all checks still requires human owner review and cannot authorize production release.
- Thresholds remain explicit policy inputs rather than hidden constants.

### What went wrong or remains missing

- Production cohort definitions, thresholds, drift method, statistical method, and approvers are not confirmed.
- No governed real outcomes or production evaluation jobs exist.

### Notes and feedback

- Unit-test thresholds are fixtures only and are not business policy.
- A new ADR is unnecessary until an irreversible framework or final production policy is selected.

### Alerts

- Do not convert `ELIGIBLE_FOR_OWNER_REVIEW` into automatic approval.
- Do not publish model-improvement claims before owner-approved policy and real evidence pass.

### Next

- Step 15: define the owner review, staged rollout, rollback, and post-release monitoring workflow.

## Step 15 - Owner review, staged rollout, rollback, and monitoring

**Status:** Completed and accepted on 2026-11-24

### What was done

- Added authenticated owner-review, rollout-policy, monitoring-check, and rollback-reference contracts.
- Added deterministic initial-stage authorization, hold, owner-promotion, and rollback-required decisions.
- Documented the staged rollout and post-release monitoring workflow without deploying anything.

### What went well

- A Step 14 gate and explicit owner approval are both required before stage 1.
- Missing or stale monitoring holds; configured critical failures require rollback.
- Passing a stage still requires another human decision and never promotes automatically.

### What went wrong or remains missing

- Real approvers, rollout cohorts, monitoring thresholds, rollback target, and telemetry are unconfirmed.
- No production deployment, rollback execution, or operational drill exists yet.

### Notes and feedback

- Test stage names, scopes, thresholds, and versions are fixtures only.
- The contract produces decisions and audit evidence; deployment remains an external controlled action.

### Alerts

- Do not begin rollout until real Step 14 evidence and an approved rollout policy exist.
- Rollback is incomplete until service, data, tenant isolation, and business-safety checks pass.

### Next

- Owner review of Steps 14 and 15, then validate production policy inputs before any deployment work.

## Step 16 - Production foundation

**Status:** Completed and accepted on 2026-11-24

### What was done

- Added durable, tenant-scoped BI batch, accepted-result, and quarantine evidence.
- Added active PostgreSQL/Redis readiness checks and fail-closed production lock selection.
- Added RLS, migration, provenance, CORS, and purchasing-role hardening.

### What went well

- No live BI, ERP, purchasing, or deployment integration was introduced.
- Cross-tenant writes, missing dependencies, and non-durable production locks fail closed.
- Legacy BI rows are retained and explicitly labeled instead of receiving invented provenance.

### What went wrong or remains missing

- No local PostgreSQL service was available for the live migration and RLS penetration test.
- BI transport, retention, production origins, secrets, and operational owners remain open.

### Notes and feedback

- The POC remains simulated; this work prepares the persistence boundary only.
- Readiness proves dependency availability, not forecast quality or evidence freshness.

### Alerts

- Do not expose BI intake or deploy until its authentication and operating policy are approved.
- Test backup restoration and migration rollback on the target PostgreSQL environment first.

### Next

- Owner review of Step 16, then choose the next approved slice: BI intake API security or persistent
  store-profile onboarding.

## Step 17 - Persistent store-profile onboarding

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added authenticated API read/update for tenant-scoped store profiles.
- Persisted characteristics, preferences, constraints, cold-start state, provenance, and audit data.
- Added a reversible migration and role, subscription, IDOR, and lifecycle tests.

### What went well

- Tenant/store identity comes only from the verified token and RLS transaction.
- Manager edits cannot overwrite the system-owned lifecycle state.
- Preferences remain constraints, not demand evidence.

### What went wrong or remains missing

- Identity-provider signup, tenant provisioning, and multi-store organizations are not defined.
- The simulated POC form is not connected to this API yet.

### Notes and feedback

- This is authenticated profile onboarding, not public account registration.
- New profiles are honestly labeled cold-start because no governed history exists.

### Alerts

- Do not expose public signup until verification, invitations, abuse controls, and tenant creation are
  approved.
- Do not connect the POC form before authentication and retry/error UX are designed.

### Next

- Owner review of Step 17, then define the secure account/tenant provisioning contract or connect an
  authenticated POC client to the profile API.

## Step 18 - Account and tenant provisioning contract

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added provider-neutral registration, identity-evidence, provisioning, invitation, and membership
  contracts.
- Added deterministic email, verification, expiry, authorization, tenant-role, and invitation gates.
- Added proposed ADR-0011 without selecting a real provider or exposing public signup.

### What went well

- Public input cannot select tenant IDs, subscriptions, lifecycle states, or roles.
- Credentials and provider tokens remain outside Tanit-Sense.
- The contract can support a future provider without coupling the domain to one vendor.

### What went wrong or remains missing

- Identity provider, MFA, recovery, tenant approval, abuse controls, and retention are unconfirmed.
- No endpoint, database persistence, email delivery, or POC connection exists yet.

### Notes and feedback

- Verified identity and provisioning authorization are separate requirements.
- Tenant invitations are admin-created, expiring, role-bounded, and identity-matched.

### Alerts

- Do not expose public registration from these contracts alone.
- Do not store passwords, verification codes, provider tokens, or recovery secrets here.

### Next

- Owner review of Step 18 and proposed ADR-0011, then select a simulated authentication adapter for
  the POC or evaluate a real identity provider separately.

## Step 19 - Simulated authenticated POC profile connection

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added a development-only simulated session endpoint with server-owned tenant, user, role, and tier.
- Connected POC login and signup to the authenticated store-profile API with in-memory persistence.
- Added visible standalone browser-only fallback and page-memory-only demo tokens.

### What went well

- The real Step 17 profile contract is exercised without a real identity provider or database.
- Production rejects the demo endpoint, and browser input cannot self-assign privileges.
- The AI, forecast, cart, and purchasing flows remain simulations.

### What went wrong or remains missing

- Profiles reset when the API process restarts.
- Real authentication, tenant provisioning, multi-store membership, and production persistence are
  still missing.

### Notes and feedback

- FastAPI local mode demonstrates the connected journey; standalone Node.js remains browser-only.
- The simulated token proves only the POC interaction, not a real user's identity.

### Alerts

- Never enable demo authentication in staging or production.
- Never use demo sessions to authorize purchasing or production access.

### Next

- Owner review of Step 19, then choose between real identity-provider evaluation and the next
  backend contract slice.

## Step 20 - Tenant-scoped store-agent context

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added a reusable context contract for the logical agent associated with each store.
- Added a read-only authenticated endpoint that loads profile, preferences, constraints, and state.
- Added stable agent identity and explicit active, cold-start, pre-opening, and inactive routing.

### What went well

- The backend contract is independent of the temporary POC frontend.
- Tenant and store identity come from authentication and fail closed on mismatches.
- One governed template serves every store without copied code or uncontrolled LLM memory.

### What went wrong or remains missing

- No workflow execution, persistent agent memory, real AI, or multi-store organization model exists.
- Cross-store intelligence remains disabled because its privacy and cohort policy is unapproved.

### Notes and feedback

- Manager preferences remain constraints, not demand evidence.
- The same store agent is loaded for authorized store users while preserving their individual role.

### Alerts

- Never allow a store-scoped request to query another tenant's raw records.
- Do not activate peer-store features before aggregation and privacy rules are approved.

### Next

- Owner review of Step 20, then connect this context to the deterministic orchestration entry point.

## Step 21 - Deterministic orchestration entry

**Status:** Completed and accepted on 2026-11-25

### What was done

- Connected authenticated store-agent context to a typed workflow-entry endpoint.
- Added store, SKU, and category request scopes with server-generated run and trace identifiers.
- Added deterministic active, cold-start, pre-opening, and inactive lifecycle routing.

### What went well

- Identity remains server-owned and cannot be injected through the request body.
- The response clearly proves that no forecast, LLM, cart, or purchase execution occurred.
- The contract remains independent of the temporary frontend.

### What went wrong or remains missing

- Workflow traces are not persisted yet.
- Evidence intake and the existing forecast graph are not executed by this step.

### Notes and feedback

- This endpoint is a safe preflight, not a forecast endpoint.
- Cold-start and pre-opening routes remain honest about missing observed demand.

### Alerts

- Do not treat `READY_FOR_EVIDENCE` as forecast readiness.
- Do not connect the restock graph until governed evidence can build its candidate contract.

### Next

- Owner review of Step 21, then implement tenant-safe evidence assembly for the orchestration graph.

## Step 22 - Tenant-safe evidence assembly

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added an internal bundle for BI, platform, external-market, and supplier evidence.
- Added tenant, store, SKU/category, validity, decay, conflict, and provenance checks.
- Added explicit collected, limited, empty, and blocked states.

### What went well

- Every tested cross-tenant evidence family fails closed.
- Missing evidence is reported without invented replacements.
- External validity and conflicts remain available for later XAI.

### What went wrong or remains missing

- No live evidence adapters or public evidence endpoint were added.
- The bundle cannot yet become a numerical forecast candidate because required mappings are open.

### Notes and feedback

- Evidence collection is not forecast readiness; every bundle states that execution is not ready.
- Store preferences remain in context and are never converted into demand evidence.

### Alerts

- Do not accept raw evidence records from browser clients.
- Do not run forecasting until the candidate-readiness contract has every required numerical field.

### Next

- Owner review of Step 22, then define the governed evidence-to-candidate readiness and mapping gate.

## Step 23 - Governed candidate-readiness gate

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added a fail-closed mapper from assembled evidence to the deterministic forecast candidate.
- Added explicit operational snapshots and deterministic platform-model output contracts.
- Added blockers for missing, ambiguous, stale, mismatched, or cross-tenant inputs.

### What went well

- No missing numerical input is silently replaced with zero.
- BI-only and platform-only cold-start paths are both supported with provenance.
- Platform-only forecasts now preserve their declared horizon instead of assuming seven days.

### What went wrong or remains missing

- No live numerical, inventory, pricing, supplier, or model adapter is connected.
- Multiple-supplier selection and operational freshness policy remain open.

### Notes and feedback

- Manager preferences are not mapped into demand quantities.
- Candidate readiness permits deterministic evaluation only, not cart approval or purchasing.

### Alerts

- Do not expose numerical snapshot submission directly to browser clients.
- Do not choose between multiple suppliers or BI results until a policy is approved.

### Next

- Owner review of Step 23, then connect ready candidates to the deterministic forecast/XAI graph.

## Step 24 - Deterministic forecast and XAI graph

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added an isolated LangGraph slice for candidate gating, hybrid fusion, and XAI generation.
- Added completed and blocked result contracts with workflow, trace, and provenance continuity.
- Added strict forecast/XAI numerical and scope consistency validation.

### What went well

- Blocked candidates cannot produce a forecast or XAI artifact.
- Ready candidates retain identical quantities and confidence across forecast and XAI.
- LLM, alert, cart, and purchasing nodes are completely absent from this graph.

### What went wrong or remains missing

- No public endpoint, durable workflow storage, or live evidence adapter invokes the graph yet.
- Successful calculation does not prove real-world accuracy or authorize release.

### Notes and feedback

- This is the reusable deterministic backend core, independent of the temporary frontend.
- The existing full replenishment orchestrator remains separate for later governed connection.

### Alerts

- Do not interpret graph completion as manager approval or purchasing authority.
- Do not expose execution until authentication, persistence, rate limits, and adapter ownership exist.

### Next

- Owner review of Step 24, then add durable workflow-result persistence and retrieval contracts.

## Step 25 - Durable workflow-result persistence

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added immutable PostgreSQL storage for completed and blocked deterministic workflow results.
- Added RLS, checksum verification, idempotent create-only persistence, and a reversible migration.
- Added authenticated read-only retrieval by workflow-run ID.

### What went well

- Identical retries do not duplicate results; changed retries and tampering fail closed.
- Browser clients cannot create, modify, delete, or choose the result tenant.
- Stored artifacts preserve trace, provenance, forecast, XAI, limitations, and blocked reasons.

### What went wrong or remains missing

- No local PostgreSQL service was available to execute the migration and live trigger/RLS test.
- Retention, archival, deletion, listing, and background-execution policies remain open.

### Notes and feedback

- Result retrieval is backend-stack independent and safe for a future TanitHub frontend.
- Persistence adds no LLM narrative, alert, cart, approval, or purchasing authority.

### Alerts

- Run migration upgrade/downgrade and RLS penetration tests on the target PostgreSQL environment.
- Approve retention/legal-deletion policy before treating database immutability as permanent policy.

### Next

- Owner review of Step 25, then define the authenticated workflow execution API and rate limits.

## Step 26 - Authenticated workflow execution API

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added an authenticated API that accepts workflow scope only and runs the server-side coordinator.
- Added tenant/user rate limiting with mandatory Redis in production and local memory in development.
- Connected server-side provider inputs through readiness, forecast/XAI, and immutable persistence.

### What went well

- Browsers cannot submit identity, evidence, inventory, supplier terms, forecasts, or model outputs.
- Rate-limit rejection happens before execution; production Redis failure fails closed.
- The coordinator preserves every existing tenant, provenance, numerical, and persistence boundary.

### What went wrong or remains missing

- Real governed input adapters are not configured, so the default endpoint honestly returns `503`.
- Production rate, concurrency, timeout, idempotency, queue, Redis, and PostgreSQL tests remain open.

### Notes and feedback

- The current 10 requests per 60 seconds default is technical protection and `[TO VALIDATE]`.
- No LLM, alert, cart, approval, or purchase action is reachable from this endpoint.

### Alerts

- Never replace the internal provider with raw browser-supplied evidence.
- Do not enable production execution until Redis, PostgreSQL, adapters, and policies are validated.

### Next

- Owner review of Step 26, then implement the first trusted read-only adapter slice for local/POC
  operational and supplier inputs without creating a direct ERP dependency.

## Step 27 - Local POC operational and supplier adapter

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added one validated synthetic SKU fixture with operational and supplier inputs.
- Added a development-only provider that scopes fixture records to the authenticated store.
- Connected local API execution through persistence while preserving missing-forecast blockers.

### What went well

- Browsers still cannot submit inventory, price, MOQ, supplier, or forecast quantities.
- Unknown SKUs and all production/staging usage fail closed.
- The complete local path honestly returns `NO_QUANTITATIVE_SOURCE` instead of inventing a forecast.

### What went wrong or remains missing

- Only `POC-SKU-001` is supported and all values are synthetic.
- No BI, deterministic platform forecast, market signal, or real supplier adapter exists.

### Notes and feedback

- The protected `data/` folder and frontend were untouched.
- The fixture proves integration behavior only and cannot support accuracy claims.

### Alerts

- Never enable or copy the POC fixture into production.
- Do not remove the quantitative-source blocker until a governed deterministic source exists.

### Next

- Owner review of Step 27, then add a deterministic simulated platform-forecast adapter so the
  local POC can exercise completed forecast and XAI output without pretending BI exists.

## Step 28 - Deterministic POC platform forecast

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added a versioned synthetic standalone platform forecast for `POC-SKU-001`.
- Added p50, p90, horizon, confidence, deterministic drivers, limitations, and provenance.
- Connected local execution through forecast, XAI, and immutable persistence.

### What went well

- The local API now returns a completed 14-day cold-start forecast with matching XAI.
- BI remains explicitly unavailable; no fake BI baseline is created.
- Disabling the platform-forecast flag preserves the missing-quantitative-source path.

### What went wrong or remains missing

- The forecast and drivers are synthetic, not trained or live market outputs.
- Only one POC SKU exists, and the frontend does not display the backend result yet.

### Notes and feedback

- The simulated result is 36–54 units with 0.62 confidence and cannot support accuracy claims.
- No LLM, alert, cart, approval, or purchasing action is involved.

### Alerts

- Never present this fixture as a BI result or real forecast performance.
- Never enable the simulated provider in staging or production.

### Next

- Owner review of Step 28, then add simulated external-market evidence with freshness, decay, and
  provenance so the POC can demonstrate moving-market context safely.

## Step 29 - POC external-market evidence

**Status:** Completed and accepted on 2026-11-25

### What was done

- Added synthetic web-trend and local-weather evidence for the POC SKU.
- Added validity, freshness, decay, confidence, source version, and provenance metadata.
- Propagated identical market evidence through candidate, forecast, and XAI contracts.

### What went well

- Web-trend decay is deterministic and its model driver links to the same evidence provenance.
- Market context is visible without independently changing the simulated forecast quantity.
- Forecast and XAI validation prevents market metadata divergence.

### What went wrong or remains missing

- Evidence and sources are synthetic; no live market provider is connected.
- Provider licensing, refresh SLA, storage, deduplication, and calibration remain open.

### Notes and feedback

- The 36–54 unit cold-start forecast remains unchanged.
- No LLM, live web call, frontend change, cart, approval, or purchase action was added.

### Alerts

- Never claim that these synthetic signals prove market accuracy or forecast uplift.
- Keep live providers blocked until allowlists, licensing, freshness, and calibration are approved.

### Next

- Owner review of Step 29, then connect the disposable POC frontend to the authenticated execution
  and result APIs so managers can see the backend cold-start forecast, XAI, and market provenance.

## Step 30 - POC frontend-to-backend workflow

**Status:** Completed and accepted on 2026-11-26

### What was done

- Connected store login/profile context to the authenticated workflow API.
- Added a manager-facing backend result panel with P50, P90, confidence, XAI, limitations, and
  market provenance.
- Added development-only tenant-scoped immutable result storage and refresh.

### What went well

- The full flow works without BI, PostgreSQL, Redis, an LLM, or purchasing integration.
- Cross-tenant result access returns `404`, and immutable refresh returns the same result.
- Desktop and mobile rendered checks passed.

### What went wrong or remains missing

- Port 8000 was occupied by the standalone browser-only server; FastAPI validation used port 8010.
- All inputs are synthetic and local results disappear when the server restarts.

### Notes and feedback

- Backend output is 36 P50, 54 P90, 62% confidence, explicitly marked `COLD START`.
- The current frontend remains disposable; the authenticated API contracts and backend logic are
  reusable.

### Alerts

- Never enable demo auth, POC fixtures, or memory persistence in staging or production.
- Do not present these results as BI output or real forecast accuracy.

### Next

- Owner review of Step 30 before selecting and defining Step 31.

## Step 31 - Deterministic draft-cart slice

**Status:** Completed, pending owner acceptance on 2026-11-26

### What was done

- Added deterministic replenishment math and constraint checks after forecast/XAI.
- Added a tenant-scoped draft cart with MOQ, pack, availability, freshness, budget, storage, and
  delivery checks.
- Added exact blockers and visible warnings without any LLM calculation.

### What went well

- The synthetic POC now proposes 12 units at 302.82 TND landed cost.
- Hard constraint failures stop the cart; missing optional settings remain visible warnings.
- The immutable workflow result carries the same draft proposal and evidence references.

### What went wrong or remains missing

- The disposable frontend does not yet render this backend draft cart.
- POC inventory, supplier, price, and forecast values remain synthetic.

### Notes and feedback

- Cart state is `DRAFT`; the line remains `PENDING` and has no approved quantity.
- No LLM, alert, approval, idempotency key, B2B call, or PO submission was added.

### Alerts

- Prices, stock, budget, availability, and delivery must be revalidated before later approval.
- Never connect a draft proposal directly to purchasing.

### Next

- Owner review of Step 31, then choose whether Step 32 renders the backend cart in the POC or adds
  deterministic business-alert generation first.

