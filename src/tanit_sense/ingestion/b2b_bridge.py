"""Adapters loading normalized B2B CSVs and canonical 4-manifest batches into typed contracts."""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import BaseModel

from tanit_sense.core.exceptions import DataQualityException
from tanit_sense.domain.actors import StoreTenant
from tanit_sense.ingestion.contracts import (
    ExternalSignalRecord,
    InventorySnapshotRecord,
    SalesDailyRecord,
    SupplierCatalogRecord,
)
from tanit_sense.ingestion.normalizer import (
    deterministic_shop_uuid,
    deterministic_supplier_uuid,
    map_region_to_geo,
)
from tanit_sense.ingestion.validator import IngestionValidator

logger = logging.getLogger(__name__)

ModelT = TypeVar("ModelT", bound=BaseModel)


@dataclass(frozen=True)
class ValidatedBatch(Generic[ModelT]):
    """Validated manifest payload accompanied by its SHA-256 batch watermark."""

    file_hash: str
    records: list[ModelT]
    skipped_duplicate: bool = False


def load_b2b_store_tenants(
    shops_csv: Path,
    *,
    include_non_retail: bool = False,
) -> list[StoreTenant]:
    """Load cleaned B2B stores from shops_b2b_clean.csv into typed StoreTenant objects."""
    allowed_types = {"RETAIL_STORE", "VIRTUAL_STORE"}
    tenants: list[StoreTenant] = []
    with shops_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            stype = row.get("shop_type_normalized", "").strip().upper()
            if not include_non_retail and stype not in allowed_types:
                continue
            geo_zone, governorate = map_region_to_geo(
                row.get("region", ""),
                row.get("country", ""),
            )
            tenants.append(
                StoreTenant(
                    store_id=deterministic_shop_uuid(row["shop_id"]),
                    name=row["shop_name"].strip(),
                    geo_zone=geo_zone,
                    governorate=governorate,
                    is_active=row.get("is_active", "true").lower() == "true",
                )
            )
    return tenants


def load_b2b_supplier_catalog(
    products_csv: Path,
    variations_csv: Path,
    *,
    default_zenlog_sla_days: int = 3,
) -> list[SupplierCatalogRecord]:
    """Map normalized B2B products & variations into SupplierCatalogRecord contracts.

    Skips orphan variations without a valid parent product/owner shop or missing EAN-13/price.
    Note: default_zenlog_sla_days=3 represents the Hybrid SLA default until ERP BL actuals arrive.
    """
    with products_csv.open("r", encoding="utf-8-sig", newline="") as p_handle:
        prods_by_id: dict[str, dict[str, str]] = {
            r["product_id"].strip(): r for r in csv.DictReader(p_handle)
        }

    records: list[SupplierCatalogRecord] = []
    with variations_csv.open("r", encoding="utf-8-sig", newline="") as v_handle:
        for var in csv.DictReader(v_handle):
            parent_id = var.get("parent_product_id", "").strip()
            ean = var.get("ean_13", "").strip()
            if not parent_id or parent_id not in prods_by_id or not ean:
                continue
            prod = prods_by_id[parent_id]
            owner_shop_id = prod.get("owner_shop_id", "").strip()
            if not owner_shop_id:
                continue

            raw_price = var.get("regular_price_tnd", "") or prod.get("prix_negoce_tnd", "")
            c1_price = float(raw_price or 0.0)
            if c1_price <= 0.0:
                continue

            p150 = int(float(var.get("stock_physical_150") or 0))
            p111 = int(float(var.get("stock_physical_111") or 0))
            pack_raw = var.get("serie_type") or prod.get("min_order_quantity") or "1"
            try:
                pack_qty = max(1, int(float(pack_raw)))
            except ValueError:
                pack_qty = 1

            records.append(
                SupplierCatalogRecord(
                    supplier_id=deterministic_supplier_uuid(owner_shop_id),
                    sku_bcu=ean,
                    carton_pack_qty=pack_qty,
                    c1_price=round(c1_price, 2),
                    available_stock=max(0, p150 + p111),
                    zenlog_sla_days=default_zenlog_sla_days,
                )
            )
    return records


def _validate_manifest_file(
    csv_path: Path,
    model_cls: type[ModelT],
    *,
    processed_hashes: set[str] | None = None,
    current_date: date | None = None,
    date_field: str | None = None,
) -> ValidatedBatch[ModelT]:
    """Generic SHA-256 deduplicated, Pydantic-validated CSV manifest loader."""
    raw_bytes = csv_path.read_bytes()
    file_hash = IngestionValidator.compute_file_hash(raw_bytes)
    if processed_hashes is not None and IngestionValidator.check_duplicate_batch(
        file_hash, processed_hashes
    ):
        return ValidatedBatch(file_hash=file_hash, records=[], skipped_duplicate=True)

    rows_text = raw_bytes.decode("utf-8-sig").splitlines()
    parsed: list[ModelT] = [model_cls.model_validate(row) for row in csv.DictReader(rows_text)]

    if current_date is not None and date_field is not None and parsed:
        latest = max(getattr(item, date_field) for item in parsed)
        if isinstance(latest, date):
            IngestionValidator.verify_data_freshness(latest, current_date)

    return ValidatedBatch(file_hash=file_hash, records=parsed, skipped_duplicate=False)


def load_sales_daily_batch(
    csv_path: Path,
    *,
    processed_hashes: set[str] | None = None,
    current_date: date | None = None,
) -> ValidatedBatch[SalesDailyRecord]:
    """Load and strictly enforce freshness & contracts on required sales_daily.csv (INV-04)."""
    return _validate_manifest_file(
        csv_path,
        SalesDailyRecord,
        processed_hashes=processed_hashes,
        current_date=current_date,
        date_field="date",
    )


def load_inventory_snapshot_batch(
    csv_path: Path,
    *,
    processed_hashes: set[str] | None = None,
    current_date: date | None = None,
) -> ValidatedBatch[InventorySnapshotRecord]:
    """Load and enforce freshness & contracts on required inventory_snapshot.csv (INV-04)."""
    return _validate_manifest_file(
        csv_path,
        InventorySnapshotRecord,
        processed_hashes=processed_hashes,
        current_date=current_date,
        date_field="date",
    )


def load_external_signals_gracefully(
    csv_path: Path,
    *,
    processed_hashes: set[str] | None = None,
    current_date: date | None = None,
) -> ValidatedBatch[ExternalSignalRecord]:
    """Neutralize missing, corrupted, or stale optional external signals safely (INV-04)."""
    if not csv_path.exists():
        logger.warning("Optional external signals file missing at %s; neutralizing.", csv_path)
        return ValidatedBatch(file_hash="", records=[], skipped_duplicate=False)
    try:
        return _validate_manifest_file(
            csv_path,
            ExternalSignalRecord,
            processed_hashes=processed_hashes,
            current_date=current_date,
            date_field="date",
        )
    except (DataQualityException, ValueError, OSError) as exc:
        logger.warning("Optional external signals neutralized (delta=0): %s", exc)
        return ValidatedBatch(file_hash="", records=[], skipped_duplicate=False)
