"""Current SQLAlchemy models for hybrid forecasting, alerts, and approved carts."""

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
    __tablename__ = "tenants"

    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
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


class StoreProfileModel(Base, TenantScopedMixin):
    __tablename__ = "store_profiles"
    __table_args__ = (UniqueConstraint("tenant_id", "store_id", name="uq_store_profile_scope"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    country_code: Mapped[str] = mapped_column(String(2), nullable=False)
    region: Mapped[str] = mapped_column(String(120), nullable=False)
    catchment_area: Mapped[str] = mapped_column(String(200), nullable=False)
    store_format: Mapped[str] = mapped_column(String(80), nullable=False)
    primary_category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    lifecycle_state: Mapped[str] = mapped_column(String(32), nullable=False)
    preferences_json: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)
    constraints_json: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)
    source_system: Mapped[str] = mapped_column(String(80), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PlatformSignalModel(Base, TenantScopedMixin):
    __tablename__ = "platform_signals"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    sku_bcu: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    signal_name: Mapped[str] = mapped_column(String(120), nullable=False)
    numeric_value: Mapped[float] = mapped_column(Float, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_version: Mapped[str] = mapped_column(String(120), nullable=False)


class BIForecastResultModel(Base, TenantScopedMixin):
    __tablename__ = "bi_forecast_results"
    __table_args__ = (
        UniqueConstraint("tenant_id", "business_key", name="uq_bi_result_business_key"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    batch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("bi_intake_batches.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    grain: Mapped[str] = mapped_column(String(32), nullable=False)
    sku_bcu: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    category_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    data_cutoff: Mapped[date] = mapped_column(Date, nullable=False)
    valid_until: Mapped[date] = mapped_column(Date, nullable=False)
    source_system: Mapped[str] = mapped_column(String(80), nullable=False)
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    p50_units: Mapped[float] = mapped_column(Float, nullable=False)
    p90_units: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_definition: Mapped[str] = mapped_column(String(240), nullable=False)
    calibration_method: Mapped[str | None] = mapped_column(String(120), nullable=True)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    cold_start: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    feature_families_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    quality_state: Mapped[str] = mapped_column(String(24), nullable=False)
    business_key: Mapped[str] = mapped_column(String(500), nullable=False)


class BIIntakeBatchModel(Base, TenantScopedMixin):
    __tablename__ = "bi_intake_batches"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    reprocessed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    accepted_count: Mapped[int] = mapped_column(Integer, nullable=False)
    quarantined_count: Mapped[int] = mapped_column(Integer, nullable=False)


class BIIntakeQuarantineModel(Base, TenantScopedMixin):
    __tablename__ = "bi_intake_quarantine"
    __table_args__ = (
        UniqueConstraint("tenant_id", "batch_id", "row_number", name="uq_bi_quarantine_row"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    batch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("bi_intake_batches.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    error_code: Mapped[str] = mapped_column(String(40), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    raw_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)


class ExternalMarketEvidenceModel(Base):
    __tablename__ = "external_market_evidence"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    geo_zone: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    evidence_type: Mapped[str] = mapped_column(String(80), nullable=False)
    normalized_score: Mapped[float] = mapped_column(Float, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_uri: Mapped[str] = mapped_column(String(500), nullable=False)
    source_version: Mapped[str] = mapped_column(String(120), nullable=False)


class HybridForecastModel(Base, TenantScopedMixin):
    __tablename__ = "hybrid_forecasts"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    sku_bcu: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(40), nullable=False)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    bi_baseline_p50_units: Mapped[float | None] = mapped_column(Float, nullable=True)
    platform_adjustment_units: Mapped[float] = mapped_column(Float, nullable=False)
    final_p50_units: Mapped[float] = mapped_column(Float, nullable=False)
    final_p90_units: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class WorkflowResultModel(Base, TenantScopedMixin):
    """Immutable deterministic workflow artifact keyed by its public run identifier."""

    __tablename__ = "workflow_results"
    __table_args__ = (UniqueConstraint("tenant_id", "trace_id", name="uq_workflow_result_trace"),)

    workflow_run_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    trace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    execution_state: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    forecast_state: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    sku_bcu: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    contract_version: Mapped[str] = mapped_column(String(16), nullable=False)
    result_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    result_sha256: Mapped[str] = mapped_column(String(64), nullable=False)


class AlertModel(Base, TenantScopedMixin):
    __tablename__ = "business_alerts"
    __table_args__ = (UniqueConstraint("tenant_id", "deduplication_key", name="uq_alert_dedup"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    store_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    affected_entity: Mapped[str] = mapped_column(String(160), nullable=False)
    alert_type: Mapped[str] = mapped_column(String(80), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    lifecycle_state: Mapped[str] = mapped_column(String(24), nullable=False)
    deduplication_key: Mapped[str] = mapped_column(String(128), nullable=False)
    evidence_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    first_observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RecommendationModel(Base, TenantScopedMixin):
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
    __tablename__ = "purchase_orders"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    recommendation_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("recommendations.id", ondelete="RESTRICT"), nullable=False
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
    __tablename__ = "audit_logs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    actor_user_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
