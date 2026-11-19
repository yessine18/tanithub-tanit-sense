"""Current intake contracts for BI results, platform context, and external evidence."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field

from tanit_sense.agents.tools import BIForecastResult


class StoreProfileRecord(BaseModel):
    tenant_id: UUID
    store_id: UUID
    name: str = Field(min_length=1, max_length=200)
    catchment_area: str = Field(min_length=1, max_length=200)
    store_format: str = Field(min_length=1, max_length=80)
    manager_preferences: dict[str, str | int | float | bool] = Field(default_factory=dict)
    updated_at: datetime


class PlatformSignalRecord(BaseModel):
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str | None = Field(default=None, max_length=64)
    signal_name: str = Field(min_length=1, max_length=120)
    numeric_value: float
    observed_at: datetime
    source_version: str = Field(min_length=1, max_length=120)


class ExternalMarketEvidenceRecord(BaseModel):
    geo_zone: str = Field(min_length=1, max_length=120)
    evidence_type: str = Field(min_length=1, max_length=80)
    normalized_score: float = Field(ge=-1.0, le=1.0)
    observed_at: datetime
    expires_at: datetime
    source_uri: str = Field(min_length=1, max_length=500)
    source_version: str = Field(min_length=1, max_length=120)


class SupplierCatalogRecord(BaseModel):
    supplier_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    carton_pack_qty: int = Field(ge=1)
    min_order_qty: int = Field(ge=1)
    base_wholesale_price_tnd: float = Field(gt=0.0)
    available_stock: int = Field(ge=0)
    delivery_lead_days: int = Field(ge=1)
    valid_on: date


__all__ = [
    "BIForecastResult",
    "ExternalMarketEvidenceRecord",
    "PlatformSignalRecord",
    "StoreProfileRecord",
    "SupplierCatalogRecord",
]
