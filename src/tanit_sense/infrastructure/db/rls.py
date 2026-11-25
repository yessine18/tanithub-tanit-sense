"""PostgreSQL Row-Level Security (RLS) policy definitions (INV-03, ADR-0005)."""

from __future__ import annotations

TENANT_SCOPED_TABLES: tuple[str, ...] = (
    "tenants",
    "products_b2b",
    "supplier_catalog",
    "store_profiles",
    "platform_signals",
    "bi_intake_batches",
    "bi_intake_quarantine",
    "bi_forecast_results",
    "hybrid_forecasts",
    "workflow_results",
    "business_alerts",
    "recommendations",
    "purchase_orders",
    "audit_logs",
)

# Fail-closed predicate: unset/empty session GUC evaluates to NULL and matches zero rows.
_TENANT_POLICY_EXPR = "tenant_id = NULLIF(CURRENT_SETTING('app.current_tenant_id', true), '')::uuid"


def enable_rls_statements(tables: tuple[str, ...] = TENANT_SCOPED_TABLES) -> list[str]:
    """Build deterministic PostgreSQL DDL statements enabling & forcing tenant RLS."""
    stmts: list[str] = []
    for table in tables:
        stmts.append(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        stmts.append(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        stmts.append(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table}")
        stmts.append(
            f"CREATE POLICY tenant_isolation_policy ON {table} "
            f"USING ({_TENANT_POLICY_EXPR}) "
            f"WITH CHECK ({_TENANT_POLICY_EXPR})"
        )
    return stmts


def disable_rls_statements(tables: tuple[str, ...] = TENANT_SCOPED_TABLES) -> list[str]:
    """Build reversible PostgreSQL DDL statements removing tenant RLS policies."""
    stmts: list[str] = []
    for table in reversed(tables):
        stmts.append(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table}")
        stmts.append(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        stmts.append(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    return stmts
