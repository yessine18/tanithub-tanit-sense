from datetime import date
from uuid import uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.ingestion.contracts import (
    ExternalSignalRecord,
    InventorySnapshotRecord,
    SalesDailyRecord,
    SupplierCatalogRecord,
)


def test_valid_sales_daily_record():
    record = SalesDailyRecord(
        store_id=uuid4(),
        date=date(2026, 11, 1),
        sku_bcu="SKU-MODE-001",
        units_sold=15,
        gross_revenue_tnd=450.0,
        returns_cod_units=2,
    )
    assert record.units_sold == 15
    assert record.returns_cod_units == 2


def test_invalid_sales_record_revenue_without_units():
    with pytest.raises(ValidationError):
        # units_sold = 0 but gross_revenue_tnd > 0 should fail validation
        SalesDailyRecord(
            store_id=uuid4(),
            date=date(2026, 11, 1),
            sku_bcu="SKU-MODE-001",
            units_sold=0,
            gross_revenue_tnd=100.0,
        )


def test_invalid_negative_inventory_rejected():
    with pytest.raises(ValidationError):
        InventorySnapshotRecord(
            store_id=uuid4(),
            date=date(2026, 11, 1),
            sku_bcu="SKU-MODE-001",
            on_hand_units=-5,
            unit_shelf_price_tnd=29.9,
        )


def test_invalid_weather_temperature_bounds():
    with pytest.raises(ValidationError):
        # 80°C exceeds maximum allowable temperature of 60°C
        ExternalSignalRecord(
            date=date(2026, 11, 1),
            geo_zone="GRAND_TUNIS",
            temp_celsius=80.0,
            precipitation_mm=0.0,
            payday_multiplier=1.2,
            social_trend_score=50.0,
        )


def test_valid_supplier_catalog_record():
    record = SupplierCatalogRecord(
        supplier_id=uuid4(),
        sku_bcu="SKU-AGRO-042",
        carton_pack_qty=24,
        c1_price=12.5,
        c2_price=11.8,
        available_stock=500,
        zenlog_sla_days=2,
    )
    assert record.carton_pack_qty == 24
    assert record.zenlog_sla_days == 2
