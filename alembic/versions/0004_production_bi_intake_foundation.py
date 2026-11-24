"""Add durable, tenant-scoped BI intake evidence and provenance.

Revision ID: 0004_bi_intake
Revises: 0003_tenant_created_at
Create Date: 2026-11-24
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from tanit_sense.infrastructure.db.rls import disable_rls_statements, enable_rls_statements

revision: str = "0004_bi_intake"
down_revision: str | Sequence[str] | None = "0003_tenant_created_at"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_TENANT_TABLES = ("bi_intake_batches", "bi_intake_quarantine")


def upgrade() -> None:
    """Persist batch evidence, quarantines, and complete BI result provenance."""
    op.create_table(
        "bi_intake_batches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("file_sha256", sa.String(64), nullable=False),
        sa.Column("reprocessed", sa.Boolean(), nullable=False),
        sa.Column("accepted_count", sa.Integer(), nullable=False),
        sa.Column("quarantined_count", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bi_intake_batches_tenant_id", "bi_intake_batches", ["tenant_id"])
    op.create_index("ix_bi_intake_batches_received_at", "bi_intake_batches", ["received_at"])
    op.create_index("ix_bi_intake_batches_file_sha256", "bi_intake_batches", ["file_sha256"])

    op.add_column("bi_forecast_results", sa.Column("batch_id", sa.Uuid(), nullable=True))
    op.add_column(
        "bi_forecast_results",
        sa.Column("grain", sa.String(32), nullable=False, server_default="STORE_SKU"),
    )
    op.add_column("bi_forecast_results", sa.Column("category_id", sa.String(80), nullable=True))
    op.add_column(
        "bi_forecast_results",
        sa.Column("source_system", sa.String(80), nullable=False, server_default="BI_ZEN"),
    )
    op.add_column(
        "bi_forecast_results",
        sa.Column(
            "confidence_definition",
            sa.String(240),
            nullable=False,
            server_default="Legacy BI confidence definition not supplied",
        ),
    )
    op.add_column(
        "bi_forecast_results", sa.Column("calibration_method", sa.String(120), nullable=True)
    )
    op.add_column(
        "bi_forecast_results",
        sa.Column("unit", sa.String(16), nullable=False, server_default="units"),
    )
    op.add_column(
        "bi_forecast_results",
        sa.Column("quality_state", sa.String(24), nullable=False, server_default="STALE"),
    )
    op.add_column("bi_forecast_results", sa.Column("business_key", sa.String(500), nullable=True))
    op.alter_column("bi_forecast_results", "sku_bcu", existing_type=sa.String(64), nullable=True)
    op.create_index("ix_bi_forecast_results_batch_id", "bi_forecast_results", ["batch_id"])
    op.create_index("ix_bi_forecast_results_category_id", "bi_forecast_results", ["category_id"])

    # Preserve pre-migration rows as explicitly stale legacy evidence rather than inventing
    # provenance. Temporarily lifting FORCE lets the table owner migrate every tenant inside this
    # transactional DDL; the fail-closed policy remains enabled and FORCE is restored immediately.
    op.execute(sa.text("ALTER TABLE bi_forecast_results NO FORCE ROW LEVEL SECURITY"))
    op.execute(
        sa.text(
            """
            INSERT INTO bi_intake_batches (
                id, tenant_id, created_at, received_at, file_sha256, reprocessed,
                accepted_count, quarantined_count
            )
            SELECT md5(tenant_id::text || '-legacy-bi-intake')::uuid,
                   tenant_id,
                   CURRENT_TIMESTAMP,
                   CURRENT_TIMESTAMP,
                   repeat('0', 64),
                   false,
                   count(*),
                   0
            FROM bi_forecast_results
            GROUP BY tenant_id
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE bi_forecast_results
            SET batch_id = md5(tenant_id::text || '-legacy-bi-intake')::uuid,
                business_key = 'LEGACY|' || id::text
            WHERE batch_id IS NULL
            """
        )
    )
    op.alter_column("bi_forecast_results", "batch_id", nullable=False)
    op.alter_column("bi_forecast_results", "business_key", nullable=False)
    op.create_foreign_key(
        "fk_bi_result_batch",
        "bi_forecast_results",
        "bi_intake_batches",
        ["batch_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.execute(sa.text("ALTER TABLE bi_forecast_results FORCE ROW LEVEL SECURITY"))

    op.create_table(
        "bi_intake_quarantine",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("batch_id", sa.Uuid(), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(40), nullable=False),
        sa.Column("message", sa.String(500), nullable=False),
        sa.Column("raw_fingerprint", sa.String(64), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["bi_intake_batches.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "batch_id", "row_number", name="uq_bi_quarantine_row"),
    )
    op.create_index("ix_bi_intake_quarantine_tenant_id", "bi_intake_quarantine", ["tenant_id"])
    op.create_index("ix_bi_intake_quarantine_batch_id", "bi_intake_quarantine", ["batch_id"])

    for ddl in enable_rls_statements(_NEW_TENANT_TABLES):
        op.execute(sa.text(ddl))

    # Legacy rows cannot be assigned to a genuine intake batch. Keep nullable fields explicit;
    # all new writes through the production repository require both values.
    op.alter_column("bi_forecast_results", "grain", server_default=None)
    op.alter_column("bi_forecast_results", "source_system", server_default=None)
    op.alter_column("bi_forecast_results", "confidence_definition", server_default=None)
    op.alter_column("bi_forecast_results", "unit", server_default=None)
    op.alter_column("bi_forecast_results", "quality_state", server_default=None)
    op.create_unique_constraint(
        "uq_bi_result_business_key", "bi_forecast_results", ["tenant_id", "business_key"]
    )


def downgrade() -> None:
    """Remove production BI intake evidence while preserving earlier BI results."""
    op.execute(sa.text("ALTER TABLE bi_forecast_results NO FORCE ROW LEVEL SECURITY"))
    op.execute(
        sa.text(
            """
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM bi_forecast_results WHERE category_id IS NOT NULL
                ) THEN
                    RAISE EXCEPTION
                        'Cannot downgrade: legacy schema cannot represent category BI results';
                END IF;
            END $$
            """
        )
    )
    op.drop_constraint("uq_bi_result_business_key", "bi_forecast_results", type_="unique")
    op.drop_constraint("fk_bi_result_batch", "bi_forecast_results", type_="foreignkey")
    op.drop_index("ix_bi_forecast_results_category_id", table_name="bi_forecast_results")
    op.drop_index("ix_bi_forecast_results_batch_id", table_name="bi_forecast_results")
    op.alter_column("bi_forecast_results", "sku_bcu", existing_type=sa.String(64), nullable=False)
    for column in (
        "business_key",
        "quality_state",
        "unit",
        "calibration_method",
        "confidence_definition",
        "source_system",
        "category_id",
        "grain",
        "batch_id",
    ):
        op.drop_column("bi_forecast_results", column)
    for ddl in disable_rls_statements(_NEW_TENANT_TABLES):
        op.execute(sa.text(ddl))
    op.drop_table("bi_intake_quarantine")
    op.drop_table("bi_intake_batches")
    op.execute(sa.text("ALTER TABLE bi_forecast_results FORCE ROW LEVEL SECURITY"))
