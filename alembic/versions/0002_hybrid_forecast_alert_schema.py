"""Add post-pivot hybrid forecast, evidence, and alert tables.

Revision ID: 0002_hybrid_scope
Revises: 0001_initial_rls
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from tanit_sense.infrastructure.db.rls import disable_rls_statements, enable_rls_statements

revision: str = "0002_hybrid_scope"
down_revision: str | Sequence[str] | None = "0001_initial_rls"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_TENANT_TABLES = (
    "store_profiles",
    "platform_signals",
    "bi_forecast_results",
    "hybrid_forecasts",
    "business_alerts",
)


def _tenant_id() -> sa.Column[object]:
    return sa.Column("tenant_id", sa.Uuid(), nullable=False, index=True)


def upgrade() -> None:
    op.create_table(
        "store_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        _tenant_id(),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("catchment_area", sa.String(200), nullable=False),
        sa.Column("store_format", sa.String(80), nullable=False),
        sa.Column("preferences_json", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "store_id", name="uq_store_profile_scope"),
    )
    op.create_index("ix_store_profiles_store_id", "store_profiles", ["store_id"])

    op.create_table(
        "platform_signals",
        sa.Column("id", sa.Uuid(), nullable=False),
        _tenant_id(),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("sku_bcu", sa.String(64), nullable=True),
        sa.Column("signal_name", sa.String(120), nullable=False),
        sa.Column("numeric_value", sa.Float(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_version", sa.String(120), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_platform_signals_store_id", "platform_signals", ["store_id"])
    op.create_index("ix_platform_signals_sku_bcu", "platform_signals", ["sku_bcu"])

    op.create_table(
        "bi_forecast_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        _tenant_id(),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("sku_bcu", sa.String(64), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_cutoff", sa.Date(), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=False),
        sa.Column("model_version", sa.String(120), nullable=False),
        sa.Column("p50_units", sa.Float(), nullable=False),
        sa.Column("p90_units", sa.Float(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("cold_start", sa.Boolean(), nullable=False),
        sa.Column("feature_families_json", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bi_forecast_results_store_id", "bi_forecast_results", ["store_id"])
    op.create_index("ix_bi_forecast_results_sku_bcu", "bi_forecast_results", ["sku_bcu"])

    op.create_table(
        "hybrid_forecasts",
        sa.Column("id", sa.Uuid(), nullable=False),
        _tenant_id(),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("sku_bcu", sa.String(64), nullable=False),
        sa.Column("state", sa.String(40), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("bi_baseline_p50_units", sa.Float(), nullable=True),
        sa.Column("platform_adjustment_units", sa.Float(), nullable=False),
        sa.Column("final_p50_units", sa.Float(), nullable=False),
        sa.Column("final_p90_units", sa.Float(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("evidence_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_hybrid_forecasts_store_id", "hybrid_forecasts", ["store_id"])
    op.create_index("ix_hybrid_forecasts_sku_bcu", "hybrid_forecasts", ["sku_bcu"])

    op.create_table(
        "business_alerts",
        sa.Column("id", sa.Uuid(), nullable=False),
        _tenant_id(),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("affected_entity", sa.String(160), nullable=False),
        sa.Column("alert_type", sa.String(80), nullable=False),
        sa.Column("severity", sa.String(24), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("lifecycle_state", sa.String(24), nullable=False),
        sa.Column("deduplication_key", sa.String(128), nullable=False),
        sa.Column("evidence_json", sa.JSON(), nullable=False),
        sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "deduplication_key", name="uq_alert_dedup"),
    )
    op.create_index("ix_business_alerts_store_id", "business_alerts", ["store_id"])

    op.create_table(
        "external_market_evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("geo_zone", sa.String(120), nullable=False),
        sa.Column("evidence_type", sa.String(80), nullable=False),
        sa.Column("normalized_score", sa.Float(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_uri", sa.String(500), nullable=False),
        sa.Column("source_version", sa.String(120), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_external_market_evidence_geo_zone", "external_market_evidence", ["geo_zone"]
    )

    for ddl in enable_rls_statements(_NEW_TENANT_TABLES):
        op.execute(sa.text(ddl))


def downgrade() -> None:
    for ddl in disable_rls_statements(_NEW_TENANT_TABLES):
        op.execute(sa.text(ddl))
    op.drop_table("external_market_evidence")
    for table in reversed(_NEW_TENANT_TABLES):
        op.drop_table(table)
