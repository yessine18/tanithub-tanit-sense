"""Versioned intake contracts for BI results, store context, and governed evidence."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from tanit_sense.agents.tools import BIForecastResult
from tanit_sense.domain.contracts import AwareDateTime, VersionedContract


class StoreLifecycleState(StrEnum):
    PRE_OPENING = "PRE_OPENING"
    COLD_START = "COLD_START"
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class BIRecordQualityState(StrEnum):
    FRESH = "FRESH"
    STALE = "STALE"


class BIIntakeErrorCode(StrEnum):
    INVALID_SCHEMA = "INVALID_SCHEMA"
    TENANT_MISMATCH = "TENANT_MISMATCH"
    FUTURE_DATA_CUTOFF = "FUTURE_DATA_CUTOFF"
    DUPLICATE_RECORD = "DUPLICATE_RECORD"


class AcceptedBIForecastRecord(VersionedContract):
    record: BIForecastResult
    quality_state: BIRecordQualityState
    business_key: str = Field(min_length=16, max_length=500)


class QuarantinedBIRecord(VersionedContract):
    row_number: int = Field(ge=1)
    error_code: BIIntakeErrorCode
    message: str = Field(min_length=1, max_length=500)
    raw_fingerprint: str = Field(pattern="^[a-f0-9]{64}$")


class BIForecastBatchOutcome(VersionedContract):
    batch_id: UUID = Field(default_factory=uuid4)
    received_at: AwareDateTime
    file_sha256: str = Field(pattern="^[a-f0-9]{64}$")
    duplicate_batch: bool = False
    reprocessed: bool = False
    accepted: list[AcceptedBIForecastRecord] = Field(default_factory=list)
    quarantined: list[QuarantinedBIRecord] = Field(default_factory=list)


class ManagerPreferences(VersionedContract):
    risk_posture: str = Field(default="BALANCED", min_length=1, max_length=40)
    primary_objective: str = Field(default="BALANCED", min_length=1, max_length=60)
    delivery_cadence: str = Field(default="WEEKLY", min_length=1, max_length=40)
    alert_preference: str = Field(default="DAILY_SUMMARY", min_length=1, max_length=40)
    local_context: str = Field(default="", max_length=500)


class OperationalConstraints(VersionedContract):
    monthly_budget_cap_tnd: float | None = Field(default=None, ge=0.0)
    storage_capacity_units: int | None = Field(default=None, ge=0)
    accepted_delivery_days: list[int] = Field(default_factory=list, max_length=7)
    logistics_mode: str = Field(default="NOT_CONFIRMED", min_length=1, max_length=40)

    @model_validator(mode="after")
    def validate_delivery_days(self) -> OperationalConstraints:
        if any(day < 1 or day > 7 for day in self.accepted_delivery_days):
            raise ValueError("accepted_delivery_days must use ISO weekday values from 1 to 7")
        if len(set(self.accepted_delivery_days)) != len(self.accepted_delivery_days):
            raise ValueError("accepted_delivery_days cannot contain duplicates")
        return self


class StoreProfileRecord(VersionedContract):
    profile_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    name: str = Field(min_length=1, max_length=200)
    country_code: str = Field(min_length=2, max_length=2, pattern="^[A-Z]{2}$")
    region: str = Field(min_length=1, max_length=120)
    catchment_area: str = Field(min_length=1, max_length=200)
    store_format: str = Field(min_length=1, max_length=80)
    primary_category: str | None = Field(default=None, max_length=80)
    lifecycle_state: StoreLifecycleState
    manager_preferences: ManagerPreferences = Field(default_factory=ManagerPreferences)
    operational_constraints: OperationalConstraints = Field(default_factory=OperationalConstraints)
    source_system: str = Field(default="TANITHUB", min_length=1, max_length=80)
    updated_at: AwareDateTime


class PlatformSignalRecord(VersionedContract):
    signal_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str | None = Field(default=None, max_length=64)
    category_id: str | None = Field(default=None, max_length=80)
    signal_name: str = Field(min_length=1, max_length=120)
    numeric_value: float
    unit: str = Field(min_length=1, max_length=40)
    event_at: AwareDateTime
    observed_at: AwareDateTime
    source_system: str = Field(min_length=1, max_length=80)
    source_version: str = Field(min_length=1, max_length=120)
    provenance_ref: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_entity_and_times(self) -> PlatformSignalRecord:
        if self.observed_at < self.event_at:
            raise ValueError("observed_at cannot precede event_at")
        if self.sku_bcu is not None and self.category_id is not None:
            raise ValueError("a platform signal cannot target both SKU and category")
        return self


class EvidenceDirection(StrEnum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"
    NEUTRAL = "NEUTRAL"


class ExternalMarketEvidenceRecord(VersionedContract):
    evidence_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID | None = None
    store_id: UUID | None = None
    geo_zone: str = Field(min_length=1, max_length=120)
    entity_type: str = Field(min_length=1, max_length=40)
    entity_id: str = Field(min_length=1, max_length=120)
    evidence_type: str = Field(min_length=1, max_length=80)
    feature_family: str | None = Field(default=None, min_length=1, max_length=120)
    direction: EvidenceDirection
    normalized_score: float = Field(ge=-1.0, le=1.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    observed_at: AwareDateTime
    valid_from: AwareDateTime
    expires_at: AwareDateTime
    decay_model: str = Field(default="NONE", min_length=1, max_length=80)
    source_uri: str = Field(min_length=1, max_length=500)
    source_version: str = Field(min_length=1, max_length=120)
    provenance_ref: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_validity_window(self) -> ExternalMarketEvidenceRecord:
        if self.expires_at <= self.valid_from:
            raise ValueError("expires_at must be after valid_from")
        if self.observed_at > self.expires_at:
            raise ValueError("observed_at cannot be after expires_at")
        if self.store_id is not None and self.tenant_id is None:
            raise ValueError("store-scoped evidence requires tenant_id")
        if self.direction == EvidenceDirection.POSITIVE and self.normalized_score < 0:
            raise ValueError("positive evidence cannot carry a negative normalized_score")
        if self.direction == EvidenceDirection.NEGATIVE and self.normalized_score > 0:
            raise ValueError("negative evidence cannot carry a positive normalized_score")
        if self.direction == EvidenceDirection.NEUTRAL and self.normalized_score != 0:
            raise ValueError("neutral evidence requires a zero normalized_score")
        return self


class SupplierCatalogRecord(VersionedContract):
    tenant_id: UUID
    supplier_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    carton_pack_qty: int = Field(ge=1)
    min_order_qty: int = Field(ge=1)
    base_wholesale_price_tnd: float = Field(gt=0.0)
    available_stock: int = Field(ge=0)
    delivery_lead_days: int = Field(ge=1)
    valid_on: date

    @model_validator(mode="after")
    def validate_pack_and_moq(self) -> SupplierCatalogRecord:
        if self.min_order_qty % self.carton_pack_qty != 0:
            raise ValueError("min_order_qty must be a carton_pack_qty multiple")
        return self


__all__ = [
    "AcceptedBIForecastRecord",
    "BIForecastBatchOutcome",
    "BIForecastResult",
    "BIIntakeErrorCode",
    "BIRecordQualityState",
    "EvidenceDirection",
    "ExternalMarketEvidenceRecord",
    "ManagerPreferences",
    "OperationalConstraints",
    "PlatformSignalRecord",
    "QuarantinedBIRecord",
    "StoreLifecycleState",
    "StoreProfileRecord",
    "SupplierCatalogRecord",
]
