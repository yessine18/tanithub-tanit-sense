"""Align post-pivot tenant tables with the shared ORM audit timestamp.

Revision ID: 0003_tenant_created_at
Revises: 0002_hybrid_scope
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_tenant_created_at"
down_revision: str | Sequence[str] | None = "0002_hybrid_scope"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = (
    "store_profiles",
    "platform_signals",
    "bi_forecast_results",
    "business_alerts",
)


def upgrade() -> None:
    """Add the non-null audit timestamp required by TenantScopedMixin."""
    for table in _TABLES:
        op.add_column(
            table,
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("CURRENT_TIMESTAMP"),
            ),
        )
        op.alter_column(table, "created_at", server_default=None)


def downgrade() -> None:
    """Remove the shared audit timestamp from post-pivot tenant tables."""
    for table in reversed(_TABLES):
        op.drop_column(table, "created_at")
