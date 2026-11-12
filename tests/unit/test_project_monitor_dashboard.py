"""Unit & API tests for project monitoring telemetry and the branded FastAPI web dashboard."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
from httpx import AsyncClient

from tanit_sense.api.main import app
from tanit_sense.api.v1.monitor import get_monitor_processed_dir, get_monitor_repo_root
from tanit_sense.domain.project_monitor import build_project_monitoring_snapshot


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _seed_ephemeral_workspace(root: Path) -> None:
    (root / "data" / "intake").mkdir(parents=True, exist_ok=True)
    (root / "data" / "synthetic").mkdir(parents=True, exist_ok=True)
    (root / "data" / "synthetic" / ".gitkeep").write_text("", encoding="utf-8")
    (root / "src" / "tanit_sense" / "core").mkdir(parents=True, exist_ok=True)
    (root / "src" / "tanit_sense" / "core" / "config.py").write_text("x = 1\n", encoding="utf-8")
    (root / "tests" / "unit").mkdir(parents=True, exist_ok=True)
    (root / "tests" / "unit" / "test_sample.py").write_text(
        "def test_alpha():\n    assert True\nasync def test_beta():\n    assert True\n",
        encoding="utf-8",
    )
    (root / "docs" / "adr").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "adr" / "0001-arch.md").write_text("# ADR 1\n", encoding="utf-8")
    (root / ".agents" / "skills" / "demo-skill").mkdir(parents=True, exist_ok=True)
    (root / ".agents" / "profiles").mkdir(parents=True, exist_ok=True)
    (root / ".agents" / "profiles" / "architect.md").write_text("# Role\n", encoding="utf-8")

    proc = root / "data" / "processed"
    _write_csv(
        proc / "products_b2b_enriched.csv",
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
                "product_id": "1",
                "parent_sku": "SKU-NEG",
                "title": "Sweater",
                "famille": "WOMEN",
                "current_price_tnd": "40.0",
                "prix_negoce_tnd": "50.0",
                "status": "ACTIVE",
            },
            {
                "product_id": "2",
                "parent_sku": "SKU-POS",
                "title": "Dress",
                "famille": "WOMEN",
                "current_price_tnd": "100.0",
                "prix_negoce_tnd": "40.0",
                "status": "ACTIVE",
            },
        ],
    )
    _write_csv(
        proc / "products_variations_b2b_clean.csv",
        [
            "variation_id",
            "is_sellable_consistent",
            "stock_status",
            "stock_physical_150",
            "stock_virtual_150",
            "stock_physical_111",
            "stock_virtual_111",
            "data_quality_flags",
        ],
        [
            {
                "variation_id": "v1",
                "is_sellable_consistent": "true",
                "stock_status": "INSTOCK",
                "stock_physical_150": "20",
                "stock_virtual_150": "4",
                "stock_physical_111": "10",
                "stock_virtual_111": "2",
                "data_quality_flags": "OK",
            }
        ],
    )
    _write_csv(
        proc / "orders_b2b_clean.csv",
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
                "order_id": "o1",
                "is_analytics_leaf": "true",
                "is_duplicate_order_number": "false",
                "created_at": "2026-10-12T10:00:00",
                "approval_duration_minutes": "15.0",
                "erp_sync_lag_seconds": "9.0",
                "shop_id": "S1",
                "shop_name": "BARSHA",
                "shop_code_erp": "ERP1",
                "total_tnd": "500.0",
                "status_name": "Synchronisee",
                "synced_to_erp": "true",
                "ostatus": "OK",
                "is_cancelled": "false",
            }
        ],
    )
    _write_csv(
        proc / "order_items_b2b_clean.csv",
        [
            "order_id",
            "parent_sku",
            "product_name",
            "famille",
            "code_saison",
            "quantity",
            "line_total_tnd",
            "order_mode",
            "ean_13",
        ],
        [
            {
                "order_id": "o1",
                "parent_sku": "SKU-POS",
                "product_name": "Dress",
                "famille": "WOMEN",
                "code_saison": "AH26",
                "quantity": "5",
                "line_total_tnd": "500.0",
                "order_mode": "colis",
                "ean_13": "1234567890123",
            }
        ],
    )
    _write_csv(
        root / "data" / "quarantine" / "b2b_quarantine_records.csv",
        ["reason"],
        [{"reason": "TEST_QUARANTINE"}],
    )


def test_build_project_monitoring_snapshot_ephemeral(tmp_path: Path) -> None:
    _seed_ephemeral_workspace(tmp_path)
    snap = build_project_monitoring_snapshot(
        repo_root=tmp_path,
        processed_dir=tmp_path / "data" / "processed",
    )

    assert snap.synthetic_files_present == 0
    assert snap.total_processed_rows == 5
    assert snap.total_quarantine_rows == 1
    assert snap.total_src_files == 1
    assert snap.test_inventory.total_test_functions == 2
    assert snap.adr_documents == ["0001-arch.md"]
    assert snap.skills_count == 1
    assert snap.agent_profiles_count == 1
    assert snap.extended_analytics is not None
    assert snap.extended_analytics.colis_vs_reassort_units == {"colis": 5, "reassort": 0}
    assert snap.extended_analytics.depot_stock_comparison["physical_150"] == 20
    assert len(snap.extended_analytics.daily_order_series) == 1


@pytest.mark.asyncio
async def test_dashboard_static_assets_and_monitor_overview_api(
    async_client: AsyncClient,
    tmp_path: Path,
) -> None:
    _seed_ephemeral_workspace(tmp_path)
    app.dependency_overrides[get_monitor_repo_root] = lambda: tmp_path
    app.dependency_overrides[get_monitor_processed_dir] = lambda: tmp_path / "data" / "processed"
    try:
        root_resp = await async_client.get("/", follow_redirects=False)
        assert root_resp.status_code == 307
        assert root_resp.headers["location"] == "/dashboard"

        html_resp = await async_client.get("/dashboard")
        assert html_resp.status_code == 200
        assert "TanitHub" in html_resp.text
        assert "IBM+Plex+Sans" in html_resp.text

        css_resp = await async_client.get("/dashboard/static/styles.css")
        assert css_resp.status_code == 200
        assert "IBM Plex Sans" in css_resp.text
        for brand_hex in ("#141B34", "#C74D26", "#0D7A6B", "#12141D"):
            assert brand_hex in css_resp.text

        js_resp = await async_client.get("/dashboard/static/app.js")
        assert js_resp.status_code == 200
        assert "/api/v1/monitor/overview" in js_resp.text

        api_resp = await async_client.get("/api/v1/monitor/overview")
        assert api_resp.status_code == 200
        payload = api_resp.json()
        assert payload["synthetic_files_present"] == 0
        assert payload["extended_analytics"]["daily_order_series"][0]["wholesale_tnd"] == 500.0
    finally:
        app.dependency_overrides.clear()
