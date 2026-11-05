# ADR-0005: Multi-Tenant Isolation via PostgreSQL Row-Level Security (RLS)

## Status
**ACCEPTED** [CONFIRMED INVARIANT] (INV-03)

## Context
Tanit-Sense serves multiple competing retail merchants within a shared database. A failure in application-level filtering (`WHERE store_id = ...`) could leak proprietary sales, margins, or customer volumes across tenant boundaries, violating commercial trust and privacy regulations.

## Decision
We enforce multi-tenant isolation at the database engine layer using **PostgreSQL Row-Level Security (RLS)**. Every database session initiated by FastAPI executes `SET LOCAL app.current_tenant_id = :tenant_id` within the active transaction. Every tenant-scoped table enforces `tenant_id = CURRENT_SETTING('app.current_tenant_id')::uuid`.

## Consequences
### Positive
- Cryptographic isolation guaranteed by the PostgreSQL kernel.
- Application-level bugs or SQL injection cannot spill data across tenants.
- Clean single-schema database architecture with minimal administrative overhead.
### Negative / Trade-offs
- Connection poolers must preserve session variables per transaction.
- Superuser bypasses RLS; application connection must use a non-superuser role.
