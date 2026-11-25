"""Add immutable tenant-scoped deterministic workflow results.

Revision ID: 0006_workflow_results
Revises: 0005_store_profiles
Create Date: 2026-11-25
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from tanit_sense.infrastructure.db.rls import disable_rls_statements, enable_rls_statements

revision: str = "0006_workflow_results"
down_revision: str | Sequence[str] | None = "0005_store_profiles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLE = "workflow_results"


def upgrade() -> None:
    op.create_table(
        _TABLE,
        sa.Column("workflow_run_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("trace_id", sa.Uuid(), nullable=False),
        sa.Column("execution_state", sa.String(24), nullable=False),
        sa.Column("forecast_state", sa.String(40), nullable=True),
        sa.Column("sku_bcu", sa.String(64), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("contract_version", sa.String(16), nullable=False),
        sa.Column("result_json", sa.JSON(), nullable=False),
        sa.Column("result_sha256", sa.String(64), nullable=False),
        sa.PrimaryKeyConstraint("workflow_run_id"),
        sa.UniqueConstraint("tenant_id", "trace_id", name="uq_workflow_result_trace"),
    )
    for column in (
        "tenant_id",
        "store_id",
        "trace_id",
        "execution_state",
        "forecast_state",
        "sku_bcu",
    ):
        op.create_index(f"ix_{_TABLE}_{column}", _TABLE, [column])

    for ddl in enable_rls_statements((_TABLE,)):
        op.execute(sa.text(ddl))
    op.execute(
        sa.text(
            "CREATE FUNCTION prevent_workflow_result_mutation() RETURNS trigger "
            "LANGUAGE plpgsql AS $$ BEGIN "
            "RAISE EXCEPTION 'workflow results are immutable'; END; $$"
        )
    )
    op.execute(
        sa.text(
            "CREATE TRIGGER workflow_results_immutable "
            "BEFORE UPDATE OR DELETE ON workflow_results "
            "FOR EACH ROW EXECUTE FUNCTION prevent_workflow_result_mutation()"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("DROP TRIGGER IF EXISTS workflow_results_immutable ON workflow_results"))
    op.execute(sa.text("DROP FUNCTION IF EXISTS prevent_workflow_result_mutation()"))
    for ddl in disable_rls_statements((_TABLE,)):
        op.execute(sa.text(ddl))
    op.drop_table(_TABLE)
