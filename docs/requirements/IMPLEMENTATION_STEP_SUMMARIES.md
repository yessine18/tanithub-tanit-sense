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

**Status:** Implemented on 2026-11-23; owner feedback pending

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

