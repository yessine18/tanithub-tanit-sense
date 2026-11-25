# Step 25 - Durable Workflow-Result Persistence

> **Status:** `[COMPLETED - AWAITING OWNER ACCEPTANCE]`
> **Date:** 2026-11-25
> **Scope:** PostgreSQL model, RLS, immutable repository, retrieval API, and reversible migration

## Purpose

Persist every completed or blocked deterministic forecast/XAI graph result as a tenant-scoped,
tamper-evident artifact. Results can be retrieved by authenticated store users without exposing a
write API or allowing another tenant to query them.

## Persisted artifact

- Workflow-run and trace identifiers.
- Tenant and store scope.
- Completed or blocked execution state.
- Forecast state and SKU index when a forecast exists.
- Full versioned deterministic forecast/XAI result JSON.
- Execution and creation timestamps.
- Contract version.
- SHA-256 checksum over canonical result content.

No LLM narrative, alert action, cart approval, or purchasing authority is added by this step.

## Persistence behavior

- The deterministic graph exposes `run_and_persist` through a create-only repository port.
- The repository verifies tenant/store scope before querying.
- A PostgreSQL transaction advisory lock serializes writes for the same workflow run.
- An identical retry returns the existing artifact without duplication.
- A retry with different content fails as an immutable conflict.
- Reads verify the checksum and indexed identity fields before returning the contract.

## Database enforcement

- New `workflow_results` table with tenant/store/trace/state indexes.
- PostgreSQL RLS is enabled and forced with the existing transaction-local tenant context.
- A database trigger rejects `UPDATE` and `DELETE` operations.
- Migration `0006_workflow_results` is reversible and removes its trigger, function, policy, and
  table during downgrade.

## Retrieval API

`GET /api/v1/workflow-results/{workflow_run_id}`

- Requires a verified tenant role and Premium/Premium TanitHub subscription.
- Uses the authenticated tenant, never a tenant supplied by the browser.
- Returns `404` for absent or foreign-tenant results.
- Returns `500` rather than corrupted content when integrity verification fails.
- Uses private no-store cache headers.
- No create, update, or delete endpoint exists.

## Validation

- Result creation stores a canonical checksum.
- Identical retries remain idempotent.
- Changed retries and checksum tampering fail closed.
- Cross-tenant writes fail before querying.
- RLS registration covers the new ORM table.
- Authenticated same-tenant retrieval succeeds; foreign tenant and Starter access fail.
- The graph can execute and persist through the create-only port.

## Limitations and alerts

- The migration was not executed locally because no PostgreSQL service is available.
- Live RLS and immutable-trigger behavior still require the target PostgreSQL integration test.
- Retention, archival, legal deletion, and operational purge policy remain `[OPEN]`.
- No listing/search endpoint exists; retrieval requires the workflow-run identifier.
- No background execution or public workflow-start endpoint exists.

## Acceptance criteria

- Stored results are tenant-isolated, immutable through normal database access, and checksum-verified.
- Repeated persistence is idempotent only when content is identical.
- Authenticated reads cannot select another tenant.
- Persistence does not grant alert, cart, approval, or purchasing authority.
