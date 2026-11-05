from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field, ValidationInfo, field_validator


class SalesDailyRecord(BaseModel):
    store_id: UUID
    date: date
    sku_bcu: str = Field(min_length=1, max_length=64)
    units_sold: int = Field(ge=0)
    gross_revenue_tnd: float = Field(ge=0.0)
    returns_cod_units: int = Field(default=0, ge=0)

    @field_validator("gross_revenue_tnd")
    @classmethod
    def validate_revenue_consistent(cls, v: float, info: ValidationInfo) -> float:
        units = info.data.get("units_sold", 0) if info.data else 0
        if units == 0 and v > 0.0:
            raise ValueError("gross_revenue_tnd must be 0.0 if units_sold is 0")
        return v


class InventorySnapshotRecord(BaseModel):
    store_id: UUID
    date: date
    sku_bcu: str = Field(min_length=1, max_length=64)
    on_hand_units: int = Field(ge=0)
    in_transit_units: int = Field(default=0, ge=0)
    unit_shelf_price_tnd: float = Field(gt=0.0)


class ExternalSignalRecord(BaseModel):
    date: date
    geo_zone: str = Field(min_length=1, max_length=32)
    temp_celsius: float = Field(ge=-10.0, le=60.0)
    precipitation_mm: float = Field(ge=0.0)
    payday_multiplier: float = Field(ge=1.00, le=1.40)
    social_trend_score: float = Field(default=0.0, ge=0.0, le=100.0)


class SupplierCatalogRecord(BaseModel):
    supplier_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    carton_pack_qty: int = Field(ge=1)
    c1_price: float = Field(gt=0.0)
    c2_price: float | None = None
    c3_price: float | None = None
    c4_price: float | None = None
    c5_price: float | None = None
    available_stock: int = Field(ge=0)
    zenlog_sla_days: int = Field(ge=1)
