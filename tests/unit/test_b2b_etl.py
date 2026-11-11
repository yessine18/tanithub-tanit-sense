"""Unit and end-to-end integration tests for the B2B ETL cleaning & unification pipeline."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from scripts.clean_and_link_b2b_data import (
    B2BIntakePaths,
    clean_actors,
    clean_categories_and_product_map,
    clean_depots,
    clean_order_statuses,
    clean_shops,
    parse_season_code,
    run_b2b_etl,
)


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    """Write fixture dictionaries cleanly with CSV headers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    """Read generated CSV output cleanly."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def test_parse_season_code_covers_seasonal_and_reconduit_codes() -> None:
    """Verify seasonal YY[AWRS] codes and permanent reconduit codes resolve without guessing."""
    assert parse_season_code("26S") == ("SUMMER", "2026", "SEASONAL_COLLECTION")
    assert parse_season_code("25W") == ("WINTER", "2025", "SEASONAL_COLLECTION")
    assert parse_season_code("26R") == ("SPRING", "2026", "SEASONAL_COLLECTION")
    assert parse_season_code("24A") == ("AUTUMN", "2024", "SEASONAL_COLLECTION")
    assert parse_season_code("RAW") == ("AUTUMN_WINTER", "", "RECONDUIT")
    assert parse_season_code("RSS") == ("SPRING_SUMMER", "", "RECONDUIT")
    assert parse_season_code("RAC") == ("ACCESSORIES", "", "RECONDUIT")
    assert parse_season_code("ATR") == ("OTHER", "", "OTHER")
    assert parse_season_code("NULL") == ("", "", "")


def test_clean_shops_quarantines_seeds_and_normalizes_valid_stores() -> None:
    """Test shops / placeholder regions are quarantined while valid store types normalize."""
    raw_shops = [
        {
            "shop_id": "41",
            "document_id": "doc41",
            "name": "Boutique1",
            "type": "outlet",
            "category": "NULL",
            "code_erp": "NULL",
            "country": "Pays",
            "region": "région 1",
            "surface": "NULL",
            "is_active": "True",
            "lnk_brand_id": "NULL",
            "raw_brand_id": "NULL",
            "created_at": "2026-02-24 13:58:37.0",
            "updated_at": "2026-04-21 15:19:42.0",
        },
        {
            "shop_id": "59",
            "document_id": "doc59",
            "name": "BARSHA SOUKRA",
            "type": "store",
            "category": "NULL",
            "code_erp": "C00002",
            "country": "Tunisia",
            "region": "TUNIS 2",
            "surface": "NULL",
            "is_active": "True",
            "lnk_brand_id": "NULL",
            "raw_brand_id": "NULL",
            "created_at": "2026-09-20 22:01:56.0",
            "updated_at": "2026-10-12 17:51:10.0",
        },
    ]
    clean, quar = clean_shops(raw_shops, Counter({"59": 18}), {"59": "1.00"})
    assert len(quar) == 1
    assert quar[0]["record_id"] == "41"
    assert quar[0]["quarantine_reason"] == "TEST_SEED_SHOP"
    assert len(clean) == 1
    assert clean[0]["shop_type_normalized"] == "RETAIL_STORE"
    assert clean[0]["has_orders_in_window"] == "true"
    assert clean[0]["margin_coeff_observed"] == "1.00"


def test_clean_depots_filters_faker_and_appends_erp_sources() -> None:
    """Lorem-Ipsum and HO seed depots are quarantined; real ESP + 150/111 remain."""
    raw_depots = [
        {
            "depot_id": "4",
            "document_id": "d4",
            "code": "esp",
            "name": "ESP",
            "type": "Regional",
            "country": "Tunisia",
            "region": "Sfax",
            "is_active": "True",
            "min": "0",
            "max": "1199",
            "description": "WAREHOUSE",
            "created_at": "2025-02-27 11:06:06",
            "updated_at": "2025-12-31 12:44:00",
        },
        {
            "depot_id": "7",
            "document_id": "d7",
            "code": "NULL",
            "name": "Anastasia Collins",
            "type": "Reprehenderit",
            "country": "Saepe",
            "region": "Molestias",
            "is_active": "True",
            "min": "NULL",
            "max": "NULL",
            "description": "NULL",
            "created_at": "2026-01-02 14:25:43",
            "updated_at": "2026-01-02 14:25:43",
        },
        {
            "depot_id": "16",
            "document_id": "d16",
            "code": "NULL",
            "name": "HO",
            "type": "depot",
            "country": "Pays",
            "region": "région HO",
            "is_active": "True",
            "min": "NULL",
            "max": "NULL",
            "description": "responsable",
            "created_at": "2026-02-24 13:57:30",
            "updated_at": "2026-02-24 14:15:00",
        },
    ]
    clean, quar = clean_depots(raw_depots)
    assert len(quar) == 2
    assert {q["quarantine_reason"] for q in quar} == {"FAKER_LOREM_IPSUM_SEED", "TEST_SEED_DEPOT"}
    assert [c["depot_code"] for c in clean] == ["ESP", "150", "111"]


def test_clean_order_statuses_separates_platform_b2b_track() -> None:
    """PLATFORM statuses + initial state 56 form PLATFORM_B2B track."""
    raw = [
        {
            "order_status_id": "56",
            "document_id": "s56",
            "name": "Commande enregistrée",
            "system_code": "NULL",
            "code_erp": "###",
            "source": "NULL",
            "sort_order": "29",
            "is_active": "True",
            "is_initial": "True",
            "is_final": "False",
            "is_cancelled": "False",
            "allows_modification": "True",
            "notify_customer": "False",
        },
        {
            "order_status_id": "49",
            "document_id": "s49",
            "name": "Livré",
            "system_code": "NULL",
            "code_erp": "013",
            "source": "NULL",
            "sort_order": "4",
            "is_active": "True",
            "is_initial": "False",
            "is_final": "False",
            "is_cancelled": "False",
            "allows_modification": "True",
            "notify_customer": "False",
        },
        {
            "order_status_id": "61",
            "document_id": "s61",
            "name": "Synchronisée avec l’ERP",
            "system_code": "SYNCED_TO_ERP",
            "code_erp": "PLATFORM:SYNCED_TO_ERP",
            "source": "PLATFORM",
            "sort_order": "40",
            "is_active": "True",
            "is_initial": "False",
            "is_final": "False",
            "is_cancelled": "False",
            "allows_modification": "False",
            "notify_customer": "True",
        },
    ]
    cleaned = clean_order_statuses(raw)
    tracks = {r["order_status_id"]: r["workflow_track"] for r in cleaned}
    assert tracks == {"56": "PLATFORM_B2B", "49": "LEGACY_ECOM_OR_PAYMENT", "61": "PLATFORM_B2B"}


def test_clean_actors_and_categories_paths() -> None:
    """Orphan user_infos quarantine once; categories build cleanest deepest path."""
    raw_actors = [
        {
            "user_info_id": "612",
            "document_id": "u612",
            "user_id": "",
            "shop_id": "",
            "shop_name": "",
            "shop_type": "",
            "shop_code_erp": "",
            "company_type": "",
            "contract_status": "",
            "margin_coeff": "1.19",
            "vat_coeff": "1.00",
            "purchase_quota": "",
            "sales_quota": "",
            "language": "fr",
            "timezone": "UTC",
            "created_at": "2026-08-03 04:13:50",
            "updated_at": "2026-08-03 04:13:50",
        },
        {
            "user_info_id": "608",
            "document_id": "u608",
            "user_id": "591",
            "shop_id": "61",
            "shop_name": "BARSHA TANIOUR",
            "shop_type": "Magasin de détail",
            "shop_code_erp": "C00006",
            "company_type": "B2B",
            "contract_status": "ACTIVE",
            "margin_coeff": "1.00",
            "vat_coeff": "1.00",
            "purchase_quota": "1.00",
            "sales_quota": "1.00",
            "language": "fr",
            "timezone": "UTC",
            "created_at": "2026-07-26 19:31:59",
            "updated_at": "2026-09-20 14:43:27",
        },
    ]
    clean_act, quar_act, margin_map = clean_actors(raw_actors)
    assert len(quar_act) == 1
    assert len(clean_act) == 1
    assert margin_map == {"61": "1.00"}

    raw_cats = [
        {
            "category_id": "2",
            "category_document_id": "c2",
            "category_name": "FEMME",
            "original_code": "1",
            "slug": "1-femme",
            "category_status": "True",
            "is_parent": "True",
            "sort_order": "0",
            "link_category_id": "",
            "link_inv_category_id": "",
            "product_id": "10",
            "category_ord": "1",
        },
        {
            "category_id": "11",
            "category_document_id": "c11",
            "category_name": "VÊTEMENTS",
            "original_code": "2",
            "slug": "2-vet",
            "category_status": "True",
            "is_parent": "True",
            "sort_order": "0",
            "link_category_id": "11",
            "link_inv_category_id": "2",
            "product_id": "10",
            "category_ord": "2",
        },
        {
            "category_id": "16",
            "category_document_id": "c16",
            "category_name": "Afficher tout",
            "original_code": "3",
            "slug": "3-all",
            "category_status": "True",
            "is_parent": "False",
            "sort_order": "0",
            "link_category_id": "16",
            "link_inv_category_id": "11",
            "product_id": "",
            "category_ord": "",
        },
        {
            "category_id": "40",
            "category_document_id": "c40",
            "category_name": "Pulls",
            "original_code": "40",
            "slug": "40-pulls",
            "category_status": "True",
            "is_parent": "False",
            "sort_order": "0",
            "link_category_id": "40",
            "link_inv_category_id": "11",
            "product_id": "10",
            "category_ord": "3",
        },
    ]
    cats, prod_map = clean_categories_and_product_map(raw_cats)
    assert len(cats) == 4
    assert prod_map["10"]["primary_category_path"] == "FEMME > VÊTEMENTS > Pulls"
    assert prod_map["10"]["category_root"] == "FEMME"


def test_run_b2b_etl_end_to_end_reconciliation(tmp_path: Path) -> None:
    """Verify full synthetic pipeline quarantines defects and reconciles leaf totals."""
    intake = tmp_path / "intake"
    processed = tmp_path / "processed"
    quarantine = tmp_path / "quarantine"

    products_csv = processed / "products_clean.csv"
    variations_csv = processed / "products_variations_clean.csv"
    _write_csv(
        products_csv,
        [
            {
                "product_id": "1185",
                "product_document_id": "pdoc",
                "parent_sku": "43BFPD03",
                "title": "PULL",
                "famille": "WOMEN",
                "status": "ACTIVE",
                "current_price_tnd": "35.90",
                "prix_negoce_tnd": "16.91",
            }
        ],
    )
    _write_csv(
        variations_csv,
        [
            {
                "variation_id": "252761",
                "ean_13": "5000004039902",
                "variation_sku": "5000004039902",
            }
        ],
    )
    _write_csv(
        intake / "ownership.csv",
        [
            {
                "product_id": "1185",
                "parent_sku": "43BFPD03",
                "owner_shop_id": "53",
                "owner_shop_name": "GRC",
                "owner_shop_type": "B2B",
                "brand_id": "8",
                "brand_name": "BARSHA",
                "brand_status": "approved",
                "domain_id": "6",
                "domain_name": "Mode",
                "saison_id": "10",
                "code_saison": "26W",
                "lib_saison": "Winter 2026",
                "saison_active": "True",
            }
        ],
    )
    _write_csv(
        intake / "categories.csv",
        [
            {
                "category_id": "2",
                "category_document_id": "cd2",
                "category_name": "FEMME",
                "original_code": "1",
                "slug": "1-femme",
                "category_status": "True",
                "is_parent": "True",
                "sort_order": "0",
                "link_category_id": "NULL",
                "link_inv_category_id": "NULL",
                "product_id": "1185",
                "category_ord": "1.0",
            }
        ],
    )
    _write_csv(
        intake / "shops.csv",
        [
            {
                "shop_id": "61",
                "document_id": "s61",
                "name": "BARSHA TANIOUR",
                "type": "Magasin de détail",
                "code_erp": "C00006",
                "country": "Tunisia",
                "region": "SFAX",
                "surface": "NULL",
                "is_active": "True",
                "lnk_brand_id": "NULL",
                "raw_brand_id": "NULL",
                "created_at": "2026-09-20 22:02:52",
                "updated_at": "2026-10-06 17:34:42",
            }
        ],
    )
    _write_csv(
        intake / "depots.csv",
        [
            {
                "depot_id": "4",
                "document_id": "d4",
                "code": "esp",
                "name": "ESP",
                "type": "Regional",
                "country": "Tunisia",
                "region": "Sfax",
                "is_active": "True",
                "min": "0",
                "max": "1199",
                "description": "WAREHOUSE",
                "created_at": "2025-02-27 11:06:06",
                "updated_at": "2025-12-31 12:44:00",
            }
        ],
    )
    _write_csv(
        intake / "statuses.csv",
        [
            {
                "order_status_id": "61",
                "document_id": "st61",
                "name": "Synchronisée avec l’ERP",
                "system_code": "SYNCED_TO_ERP",
                "code_erp": "PLATFORM:SYNCED_TO_ERP",
                "source": "PLATFORM",
                "sort_order": "40",
                "is_active": "True",
                "is_initial": "False",
                "is_final": "False",
                "is_cancelled": "False",
                "allows_modification": "False",
                "notify_customer": "True",
            }
        ],
    )
    _write_csv(
        intake / "actors.csv",
        [
            {
                "user_info_id": "608",
                "document_id": "u608",
                "user_id": "591",
                "shop_id": "61",
                "shop_name": "BARSHA TANIOUR",
                "shop_type": "Magasin de détail",
                "shop_code_erp": "C00006",
                "company_type": "B2B",
                "contract_status": "ACTIVE",
                "margin_coeff": "1.00",
                "vat_coeff": "1.00",
                "purchase_quota": "1.00",
                "sales_quota": "1.00",
                "language": "fr",
                "timezone": "UTC",
                "created_at": "2026-07-26 19:31:59",
                "updated_at": "2026-09-20 14:43:27",
            }
        ],
    )
    # 1 test order (removed), 1 root order + 1 leaf child order + concurrency duplicate pair
    _write_csv(
        intake / "orders.csv",
        [
            {
                "order_id": "477",
                "order_document_id": "od477",
                "order_number": "TEST-PARENT-CHECK",
                "created_at": "2026-10-15 10:33:52.000",
                "updated_at": "2026-10-15 10:33:52.000",
                "ostatus": "PENDING",
                "status_name": "Commande enregistrée",
                "status_code_erp": "###",
                "is_initial": "True",
                "is_final": "False",
                "is_cancelled": "False",
                "shop_id": "NULL",
                "parent_order_id": "NULL",
                "subtotal": "100.00",
                "tax": "0.00",
                "shipping": "0.00",
                "reduction": "0.00",
                "total_before_reduction": "100.00",
                "total": "100.00",
                "currency": "TND",
                "approval_status": "NOT_REQUIRED",
                "approval_requested_at": "NULL",
                "approved_at": "NULL",
                "split_by_stock": "False",
                "stock_hold_reason": "NULL",
                "erp_id": "NULL",
                "erp_sync_status": "NOT_QUEUED",
                "has_product_discrepancy": "NULL",
            },
            {
                "order_id": "585",
                "order_document_id": "od585",
                "order_number": "ORD-1",
                "created_at": "2026-10-20 15:55:14.000",
                "updated_at": "2026-10-20 16:00:28.000",
                "ostatus": "PENDING",
                "status_name": "Transmission à l’ERP",
                "status_code_erp": "PLATFORM:QUEUED_FOR_ERP",
                "is_initial": "False",
                "is_final": "False",
                "is_cancelled": "False",
                "shop_id": "NULL",
                "parent_order_id": "NULL",
                "subtotal": "33.82",
                "tax": "0.00",
                "shipping": "0.00",
                "reduction": "0.00",
                "total_before_reduction": "71.80",
                "total": "33.82",
                "currency": "TND",
                "approval_status": "APPROVED",
                "approval_requested_at": "2026-10-20 15:55:13.000",
                "approved_at": "2026-10-20 15:59:44.000",
                "split_by_stock": "False",
                "stock_hold_reason": "NULL",
                "erp_id": "NULL",
                "erp_sync_status": "SUCCESS",
                "has_product_discrepancy": "False",
            },
            {
                "order_id": "583",
                "order_document_id": "od583",
                "order_number": "ORD-1-M61",
                "created_at": "2026-10-20 15:55:14.000",
                "updated_at": "2026-10-20 16:00:27.000",
                "ostatus": "PENDING",
                "status_name": "Synchronisée avec l’ERP",
                "status_code_erp": "PLATFORM:SYNCED_TO_ERP",
                "is_initial": "False",
                "is_final": "False",
                "is_cancelled": "False",
                "shop_id": "61",
                "parent_order_id": "585",
                "subtotal": "33.82",
                "tax": "0.00",
                "shipping": "0.00",
                "reduction": "0.00",
                "total_before_reduction": "71.80",
                "total": "33.82",
                "currency": "TND",
                "approval_status": "APPROVED",
                "approval_requested_at": "2026-10-20 15:55:13.000",
                "approved_at": "2026-10-20 15:59:44.000",
                "split_by_stock": "False",
                "stock_hold_reason": "NULL",
                "erp_id": "CV26-1",
                "erp_sync_status": "SUCCESS",
                "has_product_discrepancy": "False",
            },
        ],
    )
    _write_csv(
        intake / "diag.csv",
        [
            {
                "order_id": "477",
                "order_number": "TEST-PARENT-CHECK",
                "synced_to_erp": "False",
                "erp_sync_date": "NULL",
                "erp_sync_attempts": "0",
                "erp_last_error": "NULL",
                "erp_customer_code_snapshot": "NULL",
                "invoice_id": "NULL",
                "approval_comment": "NULL",
                "has_product_discrepancy": "NULL",
                "discrepancy_details": "NULL",
            },
            {
                "order_id": "585",
                "order_number": "ORD-1",
                "synced_to_erp": "True",
                "erp_sync_date": "2026-10-20 16:00:27.000",
                "erp_sync_attempts": "0",
                "erp_last_error": "NULL",
                "erp_customer_code_snapshot": "NULL",
                "invoice_id": "NULL",
                "approval_comment": "NULL",
                "has_product_discrepancy": "False",
                "discrepancy_details": "NULL",
            },
            {
                "order_id": "583",
                "order_number": "ORD-1-M61",
                "synced_to_erp": "True",
                "erp_sync_date": "2026-10-20 16:00:27.000",
                "erp_sync_attempts": "1",
                "erp_last_error": "NULL",
                "erp_customer_code_snapshot": "C00006",
                "invoice_id": "NULL",
                "approval_comment": "Validation master",
                "has_product_discrepancy": "False",
                "discrepancy_details": "NULL",
            },
        ],
    )
    _write_csv(
        intake / "items.csv",
        [
            {
                "order_item_id": "1",
                "document_id": "i1",
                "lnk_order_id": "583",
                "lnk_product_id": "1185",
                "raw_order_id": "583",
                "raw_product_id": "1185",
                "product_sku": "43BFPD03",
                "ean_13": "5000004039902",
                "product_name": "PULL",
                "color": "BEIGE",
                "size": "XS",
                "quantity": "2",
                "qty_colis": "2",
                "qty_reassort": "0",
                "serie_type": "1",
                "order_mode": "colis",
                "source": "150",
                "price": "16.91",
                "discount": "53.00",
                "tax": "0.00",
                "total": "33.82",
                "purchase_price": "16.91",
                "purchase_currency": "TND",
                "created_at": "2026-10-20 15:55:14",
                "updated_at": "2026-10-20 15:55:14",
            },
            {
                "order_item_id": "2",
                "document_id": "i2",
                "lnk_order_id": "NULL",
                "lnk_product_id": "1185",
                "raw_order_id": "405",
                "raw_product_id": "1185",
                "product_sku": "43BFPD03",
                "ean_13": "5000004039902",
                "product_name": "PULL",
                "color": "BEIGE",
                "size": "XS",
                "quantity": "1",
                "qty_colis": "1",
                "qty_reassort": "0",
                "serie_type": "1",
                "order_mode": "colis",
                "source": "150",
                "price": "16.91",
                "discount": "53.00",
                "tax": "0.00",
                "total": "16.91",
                "purchase_price": "16.91",
                "purchase_currency": "TND",
                "created_at": "2026-10-13 10:00:00",
                "updated_at": "2026-10-13 10:00:00",
            },
            {
                "order_item_id": "3",
                "document_id": "i3",
                "lnk_order_id": "583",
                "lnk_product_id": "1185",
                "raw_order_id": "583",
                "raw_product_id": "1185",
                "product_sku": "43BFPD03",
                "ean_13": "",
                "product_name": "PULL",
                "color": "",
                "size": "",
                "quantity": "1",
                "qty_colis": "1",
                "qty_reassort": "0",
                "serie_type": "1",
                "order_mode": "colis",
                "source": "150",
                "price": "0.00",
                "discount": "0.00",
                "tax": "0.00",
                "total": "0.00",
                "purchase_price": "0.00",
                "purchase_currency": "NULL",
                "created_at": "2026-10-20 15:55:14",
                "updated_at": "2026-10-20 15:55:14",
            },
        ],
    )
    _write_csv(
        intake / "histories.csv",
        [
            {
                "history_id": "463",
                "order_id": "477",
                "order_status_id": "56",
                "status_name": "Commande enregistrée",
                "is_initial": "True",
                "is_final": "False",
                "is_cancelled": "False",
                "date_modif": "2026-10-15 10:33:52",
                "created_at": "2026-10-15 10:33:52",
                "comment": "Test",
            },
            {
                "history_id": "464",
                "order_id": "NULL",
                "order_status_id": "56",
                "status_name": "Commande enregistrée",
                "is_initial": "True",
                "is_final": "False",
                "is_cancelled": "False",
                "date_modif": "2026-10-12 10:00:00",
                "created_at": "2026-10-12 10:00:00",
                "comment": "Orphan",
            },
            {
                "history_id": "465",
                "order_id": "583",
                "order_status_id": "61",
                "status_name": "Synchronisée avec l’ERP",
                "is_initial": "False",
                "is_final": "False",
                "is_cancelled": "False",
                "date_modif": "2026-10-20 16:00:27",
                "created_at": "2026-10-20 16:00:27",
                "comment": "Synced",
            },
        ],
    )

    stats = run_b2b_etl(
        B2BIntakePaths(
            products_clean_csv=products_csv,
            variations_clean_csv=variations_csv,
            catalog_ownership_csv=intake / "ownership.csv",
            categories_csv=intake / "categories.csv",
            shops_csv=intake / "shops.csv",
            depots_csv=intake / "depots.csv",
            order_statuses_csv=intake / "statuses.csv",
            actors_csv=intake / "actors.csv",
            orders_csv=intake / "orders.csv",
            orders_diagnostics_csv=intake / "diag.csv",
            order_items_csv=intake / "items.csv",
            order_histories_csv=intake / "histories.csv",
            processed_dir=processed,
            quarantine_dir=quarantine,
        )
    )

    assert stats.orders_clean_count == 2
    assert stats.orders_quarantined_count == 1
    assert stats.order_items_clean_count == 1
    assert stats.order_items_quarantined_count == 2
    assert stats.order_histories_clean_count == 1
    assert stats.order_histories_quarantined_count == 2
    assert stats.leaf_orders_total_tnd == 33.82
    assert stats.clean_order_items_total_tnd == 33.82

    orders_out = _read_csv(processed / "orders_b2b_clean.csv")
    leaf = next(o for o in orders_out if o["order_id"] == "583")
    assert leaf["is_analytics_leaf"] == "true"
    assert leaf["corrected_retail_value_tnd"] == "71.80"
    assert leaf["erp_sync_lag_seconds"] == "313.00"
    assert leaf["erp_customer_code_snapshot"] == "C00006"

    items_out = _read_csv(processed / "order_items_b2b_clean.csv")
    assert items_out[0]["variation_id"] == "252761"
    assert items_out[0]["b2b_fulfillment_depot"] == "DEPOT_150_COLIS"
