"""Unit tests for B2B CSV bridge, BCU/COD normalization, and graceful degradation."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest

from tanit_sense.core.exceptions import DataQualityException
from tanit_sense.ingestion.b2b_bridge import (
    load_b2b_store_tenants,
    load_b2b_supplier_catalog,
    load_external_signals_gracefully,
    load_sales_daily_batch,
)
from tanit_sense.ingestion.normalizer import (
    convert_to_bcu,
    deterministic_shop_uuid,
    deterministic_supplier_uuid,
    map_region_to_geo,
    net_realized_units,
)


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def test_normalizer_helpers_and_deterministic_uuids() -> None:
    assert deterministic_shop_uuid("61") == deterministic_shop_uuid("61")
    assert deterministic_shop_uuid("61") != deterministic_supplier_uuid("61")
    assert map_region_to_geo("TUNIS 2", "Tunisia") == ("GRAND_TUNIS", "Ariana")
    assert map_region_to_geo("SFAX", "Tunisia") == ("SFAX", "Sfax")
    assert convert_to_bcu(3, 6) == 18
    assert net_realized_units(10, 3) == 7
    assert net_realized_units(2, 5) == 0


def test_load_b2b_stores_and_catalog_mapping(tmp_path: Path) -> None:
    shops_csv = tmp_path / "shops.csv"
    _write_csv(
        shops_csv,
        [
            {
                "shop_id": "53",
                "shop_name": "GRC",
                "shop_type_normalized": "B2B_ORG",
                "country": "Tunisia",
                "region": "",
                "is_active": "true",
            },
            {
                "shop_id": "61",
                "shop_name": "BARSHA TANIOUR",
                "shop_type_normalized": "RETAIL_STORE",
                "country": "Tunisia",
                "region": "SFAX",
                "is_active": "true",
            },
        ],
    )
    tenants = load_b2b_store_tenants(shops_csv)
    assert len(tenants) == 1
    assert tenants[0].name == "BARSHA TANIOUR"
    assert tenants[0].geo_zone == "SFAX"
    assert tenants[0].store_id == deterministic_shop_uuid("61")

    products_csv = tmp_path / "products.csv"
    variations_csv = tmp_path / "variations.csv"
    _write_csv(
        products_csv,
        [
            {
                "product_id": "1185",
                "owner_shop_id": "53",
                "prix_negoce_tnd": "16.91",
                "min_order_quantity": "1.00",
            }
        ],
    )
    _write_csv(
        variations_csv,
        [
            {
                "variation_id": "252761",
                "parent_product_id": "1185",
                "ean_13": "5000004039902",
                "regular_price_tnd": "16.91",
                "stock_physical_150": "6",
                "stock_physical_111": "2",
                "serie_type": "2",
            },
            {
                "variation_id": "999999",
                "parent_product_id": "",
                "ean_13": "5000009999999",
                "regular_price_tnd": "10.00",
                "stock_physical_150": "1",
                "stock_physical_111": "0",
                "serie_type": "1",
            },
        ],
    )
    catalog = load_b2b_supplier_catalog(products_csv, variations_csv)
    assert len(catalog) == 1
    assert catalog[0].sku_bcu == "5000004039902"
    assert catalog[0].carton_pack_qty == 2
    assert catalog[0].available_stock == 8
    assert catalog[0].c1_price == 16.91


def test_graceful_degradation_blocks_stale_sales_and_neutralizes_signals(tmp_path: Path) -> None:
    sales_csv = tmp_path / "sales_daily.csv"
    sid = uuid4()
    _write_csv(
        sales_csv,
        [
            {
                "store_id": str(sid),
                "date": "2026-10-01",
                "sku_bcu": "5000004039902",
                "units_sold": "5",
                "gross_revenue_tnd": "179.50",
                "returns_cod_units": "1",
            }
        ],
    )
    with pytest.raises(DataQualityException) as exc_info:
        load_sales_daily_batch(sales_csv, current_date=date(2026, 11, 11))
    assert exc_info.value.circuit_tripped is True

    # Missing or corrupt optional signals neutralize cleanly instead of halting
    missing_res = load_external_signals_gracefully(tmp_path / "missing_ext.csv")
    assert missing_res.records == []

    bad_ext = tmp_path / "bad_ext.csv"
    _write_csv(
        bad_ext,
        [
            {
                "date": "2026-11-10",
                "geo_zone": "SFAX",
                "temp_celsius": "95.0",  # out of bounds -> Pydantic error -> neutralized
                "precipitation_mm": "0.0",
                "payday_multiplier": "1.0",
                "social_trend_score": "10.0",
            }
        ],
    )
    bad_res = load_external_signals_gracefully(bad_ext, current_date=date(2026, 11, 11))
    assert bad_res.records == []
