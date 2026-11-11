"""SQLAlchemy 2.x ORM models for Tanit-Sense multi-tenant persistence."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from tanit_sense.infrastructure.db.base import Base, TenantScopedMixin, utc_now


class TenantModel(Base):
    """Multi-tenant store record enforcing self-isolation on tenant_id."""

    __tablename__ = "tenants"

    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    code_erp: Mapped[str | None] = mapped_column(String(32), nullable=True)
    store_type: Mapped[str] = mapped_column(String(32), default="RETAIL_STORE", nullable=False)
    geo_zone: Mapped[str] = mapped_column(String(64), nullable=False)
    governorate: Mapped[str] = mapped_column(String(64), nullable=False)
    subscription_tier: Mapped[str] = mapped_column(String(32), default="PREMIUM", nullable=False)
    logistics_mode: Mapped[str] = mapped_column(String(32), default="HYBRID", nullable=False)
    monthly_budget_cap_tnd: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class ProductB2BModel(Base, TenantScopedMixin):
    """Normalized product & variation SKU master synced from clean B2B catalog exports."""

    __tablename__ = "products_b2b"
    __table_args__ = (UniqueConstraint("tenant_id", "sku_bcu", name="uq_products_b2b_tenant_sku"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    sku_bcu: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    parent_sku: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    brand_name: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    famille: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    category_path: Mapped[str] = mapped_column(String(256), default="", nullable=False)
    code_saison: Mapped[str] = mapped_column(String(16), default="", nullable=False)
    color: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    size: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    current_price_tnd: Mapped[float] = mapped_column(Float, nullable=False)
    prix_negoce_tnd: Mapped[float] = mapped_column(Float, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SupplierCatalogModel(Base, TenantScopedMixin):
    """Supplier pack sizing, C1-C5 volume tiers, upstream stock, and SLA terms."""

    __tablename__ = "supplier_catalog"
    __table_args__ = (
        UniqueConstraint("tenant_id", "supplier_id", "sku_bcu", name="uq_sup_cat_tenant_sup_sku"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    supplier_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    sku_bcu: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    carton_pack_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    c1_price: Mapped[float] = mapped_column(Float, nullable=False)
    c2_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    c3_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    c4_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    c5_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    available_stock: Mapped[int] = mapped_column(Integer, nullable=False)
    zenlog_sla_days: Mapped[int] = mapped_column(Integer, nullable=False)


class SalesDailyModel(Base, TenantScopedMixin):
    """Daily retail POS sell-through and COD return telemetry per Store x SKU."""

    __tablename__ = "sales_daily"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "store_id", "date", "sku_bcu", name="uq_sales_tenant_store_date_sku"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    sku_bcu: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    units_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    gross_revenue_tnd: Mapped[float] = mapped_column(Float, nullable=False)
    returns_cod_units: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    batch_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)


class InventorySnapshotModel(Base, TenantScopedMixin):
    """Daily store closing on-hand and in-transit inventory snapshot."""

    __tablename__ = "inventory_snapshot"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "store_id", "date", "sku_bcu", name="uq_inv_tenant_store_date_sku"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    sku_bcu: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    on_hand_units: Mapped[int] = mapped_column(Integer, nullable=False)
    in_transit_units: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unit_shelf_price_tnd: Mapped[float] = mapped_column(Float, nullable=False)


class ExternalSignalModel(Base):
    """Non-tenant regional exogenous signal features (weather, payday, social trends)."""

    __tablename__ = "external_signals"
    __table_args__ = (UniqueConstraint("date", "geo_zone", name="uq_ext_sig_date_zone"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    geo_zone: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    temp_celsius: Mapped[float] = mapped_column(Float, nullable=False)
    precipitation_mm: Mapped[float] = mapped_column(Float, nullable=False)
    payday_multiplier: Mapped[float] = mapped_column(Float, nullable=False)
    social_trend_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class ForecastModel(Base, TenantScopedMixin):
    """Deterministic probabilistic demand forecasts (P10/P50/P90) logged per run."""

    __tablename__ = "forecasts"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    sku_bcu: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    demand_category: Mapped[str] = mapped_column(String(32), nullable=False)
    model_name: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    p10_demand: Mapped[float] = mapped_column(Float, nullable=False)
    p50_demand: Mapped[float] = mapped_column(Float, nullable=False)
    p90_demand: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)


class RecommendationModel(Base, TenantScopedMixin):
    """HITL restock card waiting for explicit Store Manager review (INV-02)."""

    __tablename__ = "recommendations"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    sku_bcu: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    batch_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    recommended_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    approved_qty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    carton_count: Mapped[int] = mapped_column(Integer, nullable=False)
    unlocked_price_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    effective_unit_cost: Mapped[float] = mapped_column(Float, nullable=False)
    total_landed_cost_tnd: Mapped[float] = mapped_column(Float, nullable=False)
    projected_net_margin_tnd: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="PENDING_APPROVAL", nullable=False)
    explanation_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    manager_reason_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decided_by_user_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PurchaseOrderModel(Base, TenantScopedMixin):
    """Idempotent draft Purchase Order reference dispatched after HITL approval."""

    __tablename__ = "purchase_orders"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    recommendation_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("recommendations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    external_po_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    po_status: Mapped[str] = mapped_column(
        String(64), default="DRAFT_PENDING_DISTRIBUTOR", nullable=False
    )
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    sku_bcu: Mapped[str] = mapped_column(String(64), nullable=False)
    approved_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost_tnd: Mapped[float] = mapped_column(Float, nullable=False)


class AuditLogModel(Base, TenantScopedMixin):
    """Append-only cryptographic audit event stream for governance & compliance."""

    __tablename__ = "audit_logs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    actor_user_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
