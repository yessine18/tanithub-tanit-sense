"""Initial schema with strict PostgreSQL Row-Level Security (INV-03, ADR-0005).

Revision ID: 0001_initial_rls
Revises:
Create Date: 2026-11-11 16:45:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from tanit_sense.infrastructure.db.rls import disable_rls_statements, enable_rls_statements

revision: str = "0001_initial_rls"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_INITIAL_TENANT_TABLES = (
    "tenants",
    "products_b2b",
    "supplier_catalog",
    "sales_daily",
    "inventory_snapshot",
    "forecasts",
    "recommendations",
    "purchase_orders",
    "audit_logs",
)


def upgrade() -> None:
    """Create core multi-tenant tables and enforce database-level RLS policies."""
    op.create_table(
        "tenants",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("code_erp", sa.String(length=32), nullable=True),
        sa.Column("store_type", sa.String(length=32), nullable=False),
        sa.Column("geo_zone", sa.String(length=64), nullable=False),
        sa.Column("governorate", sa.String(length=64), nullable=False),
        sa.Column("subscription_tier", sa.String(length=32), nullable=False),
        sa.Column("logistics_mode", sa.String(length=32), nullable=False),
        sa.Column("monthly_budget_cap_tnd", sa.Float(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("tenant_id"),
    )

    op.create_table(
        "products_b2b",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sku_bcu", sa.String(length=64), nullable=False),
        sa.Column("parent_sku", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("brand_name", sa.String(length=64), nullable=False),
        sa.Column("famille", sa.String(length=64), nullable=False),
        sa.Column("category_path", sa.String(length=256), nullable=False),
        sa.Column("code_saison", sa.String(length=16), nullable=False),
        sa.Column("color", sa.String(length=64), nullable=False),
        sa.Column("size", sa.String(length=32), nullable=False),
        sa.Column("current_price_tnd", sa.Float(), nullable=False),
        sa.Column("prix_negoce_tnd", sa.Float(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "sku_bcu", name="uq_products_b2b_tenant_sku"),
    )
    op.create_index("ix_products_b2b_tenant_id", "products_b2b", ["tenant_id"])
    op.create_index("ix_products_b2b_sku_bcu", "products_b2b", ["sku_bcu"])
    op.create_index("ix_products_b2b_parent_sku", "products_b2b", ["parent_sku"])

    op.create_table(
        "supplier_catalog",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("sku_bcu", sa.String(length=64), nullable=False),
        sa.Column("carton_pack_qty", sa.Integer(), nullable=False),
        sa.Column("c1_price", sa.Float(), nullable=False),
        sa.Column("c2_price", sa.Float(), nullable=True),
        sa.Column("c3_price", sa.Float(), nullable=True),
        sa.Column("c4_price", sa.Float(), nullable=True),
        sa.Column("c5_price", sa.Float(), nullable=True),
        sa.Column("available_stock", sa.Integer(), nullable=False),
        sa.Column("zenlog_sla_days", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "supplier_id", "sku_bcu", name="uq_sup_cat_tenant_sup_sku"
        ),
    )
    op.create_index("ix_supplier_catalog_tenant_id", "supplier_catalog", ["tenant_id"])
    op.create_index("ix_supplier_catalog_supplier_id", "supplier_catalog", ["supplier_id"])
    op.create_index("ix_supplier_catalog_sku_bcu", "supplier_catalog", ["sku_bcu"])

    op.create_table(
        "sales_daily",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("sku_bcu", sa.String(length=64), nullable=False),
        sa.Column("units_sold", sa.Integer(), nullable=False),
        sa.Column("gross_revenue_tnd", sa.Float(), nullable=False),
        sa.Column("returns_cod_units", sa.Integer(), nullable=False),
        sa.Column("batch_sha256", sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "store_id", "date", "sku_bcu", name="uq_sales_tenant_store_date_sku"
        ),
    )
    op.create_index("ix_sales_daily_tenant_id", "sales_daily", ["tenant_id"])
    op.create_index("ix_sales_daily_store_id", "sales_daily", ["store_id"])
    op.create_index("ix_sales_daily_date", "sales_daily", ["date"])
    op.create_index("ix_sales_daily_sku_bcu", "sales_daily", ["sku_bcu"])

    op.create_table(
        "inventory_snapshot",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("sku_bcu", sa.String(length=64), nullable=False),
        sa.Column("on_hand_units", sa.Integer(), nullable=False),
        sa.Column("in_transit_units", sa.Integer(), nullable=False),
        sa.Column("unit_shelf_price_tnd", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "store_id", "date", "sku_bcu", name="uq_inv_tenant_store_date_sku"
        ),
    )
    op.create_index("ix_inventory_snapshot_tenant_id", "inventory_snapshot", ["tenant_id"])
    op.create_index("ix_inventory_snapshot_store_id", "inventory_snapshot", ["store_id"])
    op.create_index("ix_inventory_snapshot_date", "inventory_snapshot", ["date"])
    op.create_index("ix_inventory_snapshot_sku_bcu", "inventory_snapshot", ["sku_bcu"])

    op.create_table(
        "external_signals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("geo_zone", sa.String(length=32), nullable=False),
        sa.Column("temp_celsius", sa.Float(), nullable=False),
        sa.Column("precipitation_mm", sa.Float(), nullable=False),
        sa.Column("payday_multiplier", sa.Float(), nullable=False),
        sa.Column("social_trend_score", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", "geo_zone", name="uq_ext_sig_date_zone"),
    )
    op.create_index("ix_external_signals_date", "external_signals", ["date"])
    op.create_index("ix_external_signals_geo_zone", "external_signals", ["geo_zone"])

    op.create_table(
        "forecasts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("sku_bcu", sa.String(length=64), nullable=False),
        sa.Column("forecast_date", sa.Date(), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("demand_category", sa.String(length=32), nullable=False),
        sa.Column("model_name", sa.String(length=64), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("p10_demand", sa.Float(), nullable=False),
        sa.Column("p50_demand", sa.Float(), nullable=False),
        sa.Column("p90_demand", sa.Float(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_forecasts_tenant_id", "forecasts", ["tenant_id"])
    op.create_index("ix_forecasts_store_id", "forecasts", ["store_id"])
    op.create_index("ix_forecasts_sku_bcu", "forecasts", ["sku_bcu"])
    op.create_index("ix_forecasts_forecast_date", "forecasts", ["forecast_date"])

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("sku_bcu", sa.String(length=64), nullable=False),
        sa.Column("batch_date", sa.Date(), nullable=False),
        sa.Column("recommended_qty", sa.Integer(), nullable=False),
        sa.Column("approved_qty", sa.Integer(), nullable=True),
        sa.Column("carton_count", sa.Integer(), nullable=False),
        sa.Column("unlocked_price_tier", sa.String(length=32), nullable=False),
        sa.Column("effective_unit_cost", sa.Float(), nullable=False),
        sa.Column("total_landed_cost_tnd", sa.Float(), nullable=False),
        sa.Column("projected_net_margin_tnd", sa.Float(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("explanation_text", sa.Text(), nullable=False),
        sa.Column("manager_reason_code", sa.String(length=64), nullable=True),
        sa.Column("decided_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_recommendations_tenant_id", "recommendations", ["tenant_id"])
    op.create_index("ix_recommendations_store_id", "recommendations", ["store_id"])
    op.create_index("ix_recommendations_sku_bcu", "recommendations", ["sku_bcu"])
    op.create_index("ix_recommendations_batch_date", "recommendations", ["batch_date"])

    op.create_table(
        "purchase_orders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recommendation_id", sa.Uuid(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("external_po_ref", sa.String(length=64), nullable=True),
        sa.Column("po_status", sa.String(length=64), nullable=False),
        sa.Column("store_id", sa.Uuid(), nullable=False),
        sa.Column("sku_bcu", sa.String(length=64), nullable=False),
        sa.Column("approved_qty", sa.Integer(), nullable=False),
        sa.Column("unit_cost_tnd", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(
            ["recommendation_id"],
            ["recommendations.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index("ix_purchase_orders_tenant_id", "purchase_orders", ["tenant_id"])
    op.create_index("ix_purchase_orders_store_id", "purchase_orders", ["store_id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=False),
        sa.Column("actor_role", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("payload_sha256", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_tenant_id", "audit_logs", ["tenant_id"])

    # Freeze the original table set so later RLS additions do not rewrite this migration.
    for ddl in enable_rls_statements(_INITIAL_TENANT_TABLES):
        op.execute(sa.text(ddl))


def downgrade() -> None:
    """Drop RLS policies and all initial Tanit-Sense tables."""
    for ddl in disable_rls_statements(_INITIAL_TENANT_TABLES):
        op.execute(sa.text(ddl))

    op.drop_table("audit_logs")
    op.drop_table("purchase_orders")
    op.drop_table("recommendations")
    op.drop_table("forecasts")
    op.drop_table("external_signals")
    op.drop_table("inventory_snapshot")
    op.drop_table("sales_daily")
    op.drop_table("supplier_catalog")
    op.drop_table("products_b2b")
    op.drop_table("tenants")
