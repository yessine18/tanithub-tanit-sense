"""Unit & API tests for real B2B catalog health and order operations diagnostics."""

from __future__ import annotations

import csv
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient

from tanit_sense.api.main import app
from tanit_sense.api.v1.b2b_ops import get_processed_data_dir
from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, create_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.b2b_diagnostics import (
    build_b2b_operations_report,
    build_catalog_health_report,
)


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _seed_ephemeral_b2b_processed_dir(base_dir: Path) -> None:
    _write_csv(
        base_dir / "products_b2b_enriched.csv",
        [
            "product_id",
            "parent_sku",
            "title",
            "famille",
            "current_price_tnd",
            "prix_negoce_tnd",
            "status",
        ],
        [
            {
                "product_id": "101",
                "parent_sku": "SKU-LOSS",
                "title": "Pull Laine",
                "famille": "WOMEN",
                "current_price_tnd": "50.0",
                "prix_negoce_tnd": "55.0",
                "status": "ACTIVE",
            },
            {
                "product_id": "102",
                "parent_sku": "SKU-OK",
                "title": "Robe Ete",
                "famille": "WOMEN",
                "current_price_tnd": "100.0",
                "prix_negoce_tnd": "40.0",
                "status": "INACTIVE",
            },
        ],
    )
    _write_csv(
        base_dir / "products_variations_b2b_clean.csv",
        [
            "variation_id",
            "is_sellable_consistent",
            "stock_status",
            "stock_physical_150",
            "stock_physical_111",
            "data_quality_flags",
        ],
        [
            {
                "variation_id": "v1",
                "is_sellable_consistent": "true",
                "stock_status": "INSTOCK",
                "stock_physical_150": "30",
                "stock_physical_111": "12",
                "data_quality_flags": "OK",
            },
            {
                "variation_id": "v2",
                "is_sellable_consistent": "false",
                "stock_status": "OUTOFSTOCK",
                "stock_physical_150": "0",
                "stock_physical_111": "5",
                "data_quality_flags": "SALE_BELOW_REGULAR|INACTIVE_PARENT_ACTIVE_VARIATION",
            },
        ],
    )
    _write_csv(
        base_dir / "orders_b2b_clean.csv",
        [
            "order_id",
            "is_analytics_leaf",
            "is_duplicate_order_number",
            "created_at",
            "approval_duration_minutes",
            "erp_sync_lag_seconds",
            "shop_id",
            "shop_name",
            "shop_code_erp",
            "total_tnd",
            "status_name",
            "synced_to_erp",
            "ostatus",
            "is_cancelled",
        ],
        [
            {
                "order_id": "root-1",
                "is_analytics_leaf": "false",
                "is_duplicate_order_number": "true",
                "created_at": "2026-10-10T09:00:00",
                "approval_duration_minutes": "20.0",
                "erp_sync_lag_seconds": "",
                "shop_id": "S1",
                "shop_name": "BARSHA",
                "shop_code_erp": "ERP1",
                "total_tnd": "1000.0",
                "status_name": "Divisee",
                "synced_to_erp": "false",
                "ostatus": "STOCK_SPLIT_HOLD",
                "is_cancelled": "false",
            },
            {
                "order_id": "leaf-1",
                "is_analytics_leaf": "true",
                "is_duplicate_order_number": "true",
                "created_at": "2026-10-10T09:05:00",
                "approval_duration_minutes": "40.0",
                "erp_sync_lag_seconds": "12.0",
                "shop_id": "S1",
                "shop_name": "BARSHA",
                "shop_code_erp": "ERP1",
                "total_tnd": "600.0",
                "status_name": "Synchronisee ERP",
                "synced_to_erp": "true",
                "ostatus": "OK",
                "is_cancelled": "false",
            },
            {
                "order_id": "leaf-2",
                "is_analytics_leaf": "true",
                "is_duplicate_order_number": "false",
                "created_at": "2026-10-11T11:00:00",
                "approval_duration_minutes": "",
                "erp_sync_lag_seconds": "",
                "shop_id": "S2",
                "shop_name": "SOUSSE",
                "shop_code_erp": "ERP2",
                "total_tnd": "250.0",
                "status_name": "En attente de stock",
                "synced_to_erp": "false",
                "ostatus": "ON_HOLD_STOCK",
                "is_cancelled": "false",
            },
        ],
    )
    _write_csv(
        base_dir / "order_items_b2b_clean.csv",
        [
            "order_id",
            "parent_sku",
            "product_name",
            "famille",
            "quantity",
            "line_total_tnd",
            "order_mode",
            "ean_13",
        ],
        [
            {
                "order_id": "leaf-1",
                "parent_sku": "SKU-OK",
                "product_name": "Robe Ete",
                "famille": "WOMEN",
                "quantity": "10",
                "line_total_tnd": "600.0",
                "order_mode": "colis",
                "ean_13": "1234567890123",
            },
            {
                "order_id": "leaf-2",
                "parent_sku": "SKU-LOSS",
                "product_name": "Pull Laine",
                "famille": "MAN",
                "quantity": "5",
                "line_total_tnd": "250.0",
                "order_mode": "reassort",
                "ean_13": "9876543210987",
            },
        ],
    )


def test_b2b_diagnostics_domain_reports_on_ephemeral_csvs(tmp_path: Path) -> None:
    _seed_ephemeral_b2b_processed_dir(tmp_path)

    catalog = build_catalog_health_report(tmp_path)
    assert catalog.total_products == 2
    assert catalog.active_products == 1
    assert catalog.inactive_products == 1
    assert catalog.total_physical_units_depot_150 == 30
    assert catalog.total_physical_units_depot_111 == 17
    assert catalog.negative_margin_products_count == 1
    assert catalog.top_negative_margin_skus[0].parent_sku == "SKU-LOSS"
    assert catalog.variation_quality_flag_counts["SALE_BELOW_REGULAR"] == 1
    assert catalog.variation_quality_flag_counts["INACTIVE_PARENT_ACTIVE_VARIATION"] == 1

    ops = build_b2b_operations_report(tmp_path)
    assert ops.clean_root_orders == 1
    assert ops.clean_leaf_orders == 2
    assert ops.duplicate_order_number_rows == 2
    assert ops.total_ordered_units == 15
    assert ops.total_wholesale_tnd == pytest.approx(850.0)
    assert ops.erp_synced_leaf_count == 1
    assert ops.stock_hold_leaf_count == 1
    assert ops.colis_lines_count == 1
    assert ops.reassort_lines_count == 1
    assert ops.median_master_approval_minutes == pytest.approx(30.0)
    assert ops.median_erp_sync_seconds == pytest.approx(12.0)
    assert ops.store_summaries[0].shop_name == "BARSHA"


@pytest.mark.asyncio
async def test_b2b_ops_endpoints_rbac_and_responses(
    async_client: AsyncClient,
    tmp_path: Path,
) -> None:
    _seed_ephemeral_b2b_processed_dir(tmp_path)
    app.dependency_overrides[get_processed_data_dir] = lambda: tmp_path
    try:
        unauth = await async_client.get("/api/v1/b2b/catalog/health")
        assert unauth.status_code == 401

        starter_token = create_access_token(
            user_id=uuid4(),
            tenant_id=uuid4(),
            role=PlatformRole.TENANT_PURCHASER,
            subscription_tier=SubscriptionTier.STARTER,
            secret_key=settings.SECRET_KEY,
        )
        starter_resp = await async_client.get(
            "/api/v1/b2b/catalog/health",
            headers={"Authorization": f"Bearer {starter_token}"},
        )
        assert starter_resp.status_code == 403

        premium_token = create_access_token(
            user_id=uuid4(),
            tenant_id=uuid4(),
            role=PlatformRole.TENANT_VIEWER,
            subscription_tier=SubscriptionTier.PREMIUM,
            secret_key=settings.SECRET_KEY,
        )
        cat_resp = await async_client.get(
            "/api/v1/b2b/catalog/health",
            headers={"Authorization": f"Bearer {premium_token}"},
        )
        assert cat_resp.status_code == 200
        assert cat_resp.json()["negative_margin_products_count"] == 1

        ord_resp = await async_client.get(
            "/api/v1/b2b/orders/analytics",
            headers={"Authorization": f"Bearer {premium_token}"},
        )
        assert ord_resp.status_code == 200
        assert ord_resp.json()["clean_leaf_orders"] == 2
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_b2b_ops_missing_dir_returns_404(
    async_client: AsyncClient,
    tmp_path: Path,
) -> None:
    missing = tmp_path / "nonexistent"
    app.dependency_overrides[get_processed_data_dir] = lambda: missing
    try:
        token = create_access_token(
            user_id=uuid4(),
            tenant_id=uuid4(),
            role=PlatformRole.TENANT_ADMIN,
            subscription_tier=SubscriptionTier.PREMIUM_TANITHUB,
            secret_key=settings.SECRET_KEY,
        )
        resp = await async_client.get(
            "/api/v1/b2b/catalog/health",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.skipif(
    not Path("data/processed/products_b2b_enriched.csv").exists(),
    reason="Real B2B processed CSVs not present locally",
)
@pytest.mark.asyncio
async def test_real_processed_b2b_endpoints_readonly(async_client: AsyncClient) -> None:
    token = create_access_token(
        user_id=uuid4(),
        tenant_id=uuid4(),
        role=PlatformRole.TENANT_ADMIN,
        subscription_tier=SubscriptionTier.PREMIUM,
        secret_key=settings.SECRET_KEY,
    )
    headers = {"Authorization": f"Bearer {token}"}
    cat_resp = await async_client.get("/api/v1/b2b/catalog/health", headers=headers)
    ord_resp = await async_client.get("/api/v1/b2b/orders/analytics", headers=headers)

    assert cat_resp.status_code == 200
    assert ord_resp.status_code == 200
    cat_data = cat_resp.json()
    ord_data = ord_resp.json()
    assert cat_data["total_products"] > 0
    assert cat_data["total_variations"] > 0
    assert ord_data["clean_leaf_orders"] > 0
    assert ord_data["total_ordered_units"] > 0
