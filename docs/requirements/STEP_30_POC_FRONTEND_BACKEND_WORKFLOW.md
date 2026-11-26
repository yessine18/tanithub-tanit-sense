# Step 30 - POC Frontend-to-Backend Workflow

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-26
> **Date:** 2026-11-25
> **Scope:** Disposable POC frontend connected to authenticated development-only workflow APIs

## Purpose

Let a store manager run and inspect the governed deterministic forecast/XAI slice from the POC
interface without requiring BI results, PostgreSQL, Redis, a live LLM, or purchasing integration.

## Implemented flow

1. Existing-store login creates a short-lived simulated API session and saves the store profile.
2. Store switching creates a new store-scoped simulated session and profile context.
3. The manager runs `POC-SKU-001` through `POST /api/v1/workflow-executions`.
4. The interface shows cold-start state, P50, P90, confidence, XAI source, limitations, and external
   market provenance.
5. The manager can reload the same immutable result through `GET /api/v1/workflow-results/{id}`.

## Development-only persistence

- Local development uses a coroutine-safe, tenant-scoped, create-once in-memory result repository.
- The repository is selected only when demo authentication is explicitly enabled in development.
- Staging and production continue to require the PostgreSQL workflow-result repository.
- Result access is scoped by the authenticated tenant; another demo tenant receives `404`.

## UX and safety boundaries

- The uncertainty interval is presented before explanations and market evidence.
- `COLD START` is visible as text, not color alone.
- BI unavailability and synthetic model limitations remain explicit.
- Market evidence exposes freshness, confidence, decay, source version, and provenance.
- Server-provided text is rendered with `textContent`; it is not injected as HTML.
- The page states that no LLM, cart, or purchasing action is used.
- Standalone port-8000 mode remains a clear browser-only fallback.

## Validation

- Authenticated login, profile save, workflow execution, immutable refresh, and cross-tenant hiding
  are integration-tested without a real database.
- Dashboard structure, JavaScript safeguards, and responsive styles are covered by tests.
- The full rendered flow was verified against FastAPI on desktop and a 390 x 844 mobile viewport.
- Mobile validation showed the complete result panel without material horizontal overflow.

## Limitations and alerts

- All numerical and market inputs remain synthetic POC fixtures.
- Results exist only in process memory and disappear when the development server restarts.
- The UI is disposable and is not the future TanitHub production frontend.
- This step does not add live BI, inventory, supplier, market-provider, LLM, cart, or purchase actions.
- Never enable demo authentication, POC inputs, or in-memory result persistence in staging or
  production.

## Acceptance criteria

- A locally authenticated manager can run and refresh the deterministic POC result.
- The displayed quantities match the backend contract: P50 36, P90 54, confidence 62%.
- Cold-start, missing BI, limitations, and market provenance are directly visible.
- Results remain tenant-scoped and immutable.
- Browser-only mode fails visibly and does not claim backend execution.

