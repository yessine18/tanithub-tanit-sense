"""B2B relational cleaning, enrichment, and unification ETL pipeline.

Reads cleaned catalog outputs and raw PostgreSQL B2B exports from data/intake/,
enforces referential integrity across shops, depots, actors, workflow states,
orders (with Query 5 ERP diagnostics), order_items, and status histories, and
writes clean analytics-ready CSVs + an auditable quarantine register.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from scripts.clean_and_link_intake_catalog import (
    load_repaired_catalog,
    normalize_bool,
    normalize_text,
    normalize_timestamp,
)

SEASON_SUFFIX_MAP: dict[str, str] = {
    "A": "AUTUMN",
    "W": "WINTER",
    "R": "SPRING",
    "S": "SUMMER",
}

PERMANENT_SEASON_MAP: dict[str, tuple[str, str]] = {
    "RAW": ("AUTUMN_WINTER", "RECONDUIT"),
    "RSS": ("SPRING_SUMMER", "RECONDUIT"),
    "RAC": ("ACCESSORIES", "RECONDUIT"),
    "ATR": ("OTHER", "OTHER"),
}

SHOP_TYPE_MAP: dict[str, str] = {
    "store": "RETAIL_STORE",
    "magasin de détail": "RETAIL_STORE",
    "magasin virtuel": "VIRTUAL_STORE",
    "b2b": "B2B_ORG",
    "wl": "WHITE_LABEL",
    "admin": "PLATFORM_ADMIN",
    "outlet": "OUTLET_SEED",
}

ORDER_SOURCE_DEPOT_MAP: dict[str, str] = {
    "150": "DEPOT_150_COLIS",
    "111": "DEPOT_111_REASSORT",
}

FAKER_DEPOT_MARKERS = (
    "qui animi",
    "gemma franco",
    "anastasia collins",
    "lance gill",
    "lacota palmer",
    "lorem",
    "volupta",
    "nihil",
    "laudant",
)


@dataclass(frozen=True)
class B2BIntakePaths:
    """Explicit input and output paths for the B2B ETL pipeline."""

    catalog_ownership_csv: Path
    categories_csv: Path
    shops_csv: Path
    depots_csv: Path
    order_statuses_csv: Path
    actors_csv: Path
    orders_csv: Path
    orders_diagnostics_csv: Path
    order_items_csv: Path
    order_histories_csv: Path
    processed_dir: Path
    quarantine_dir: Path
    products_clean_csv: Path | None = None
    variations_clean_csv: Path | None = None
    catalog_xlsx_path: Path | None = None
    variation_parent_link_csv: Path | None = None


@dataclass(frozen=True)
class B2BETLStats:
    """Quantitative verification summary of the B2B cleaning run."""

    products_enriched_count: int
    categories_clean_count: int
    shops_clean_count: int
    shops_quarantined_count: int
    depots_clean_count: int
    depots_quarantined_count: int
    order_statuses_clean_count: int
    actors_clean_rows_count: int
    actors_quarantined_count: int
    orders_clean_count: int
    orders_leaf_count: int
    orders_root_count: int
    duplicate_order_number_rows_count: int
    orders_quarantined_count: int
    order_items_clean_count: int
    order_items_quarantined_count: int
    order_histories_clean_count: int
    order_histories_quarantined_count: int
    leaf_orders_total_tnd: float
    clean_order_items_total_tnd: float
    quarantine_total_rows: int


def _clean_cell(val: str | None) -> str:
    """Convert None/NULL sentinels to '' and strip outer whitespace."""
    if val is None:
        return ""
    stripped = val.strip()
    return "" if stripped.upper() == "NULL" else stripped


def _read_csv_dicts(path: Path) -> list[dict[str, str]]:
    """Read a UTF-8/BOM CSV file with normalized whitespace & NULL sentinels."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [
            {k: _clean_cell(v) for k, v in row.items() if k is not None}
            for row in csv.DictReader(handle)
        ]


def _write_csv_dicts(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    """Write dictionaries deterministically to UTF-8 BOM CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        if rows:
            writer.writerows(rows)


def _quarantine_entry(
    source: str,
    record_id: str,
    reference_code: str,
    reason: str,
    details: str,
) -> dict[str, str]:
    """Create a uniform quarantine audit log record."""
    return {
        "quarantine_source": source,
        "record_id": record_id,
        "reference_code": reference_code,
        "quarantine_reason": reason,
        "details": normalize_text(details),
    }


def _parse_iso_dt(raw: str) -> datetime | None:
    """Parse PostgreSQL timestamp text or return None."""
    val = _clean_cell(raw)
    if not val:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(val, fmt)
        except ValueError:
            continue
    return None


def parse_season_code(code: str) -> tuple[str, str, str]:
    """Parse observed Strapi saison code into (season_group, season_year, collection_type)."""
    norm = _clean_cell(code).upper()
    if not norm:
        return "", "", ""
    match = re.fullmatch(r"(\d{2})([AWRS])", norm)
    if match:
        year = str(2000 + int(match.group(1)))
        season_name = SEASON_SUFFIX_MAP[match.group(2)]
        return season_name, year, "SEASONAL_COLLECTION"
    if norm in PERMANENT_SEASON_MAP:
        group, ctype = PERMANENT_SEASON_MAP[norm]
        return group, "", ctype
    return norm, "", "UNKNOWN"


def _normalize_country(raw: str) -> str:
    """Normalize country casing and discard placeholder tokens."""
    val = _clean_cell(raw)
    if not val or val.lower() == "pays":
        return ""
    if val.upper() == "ALGERIA":
        return "Algeria"
    if val.upper() == "TUNISIA":
        return "Tunisia"
    return val.title()


def clean_shops(
    shop_rows: list[dict[str, str]],
    orders_child_counts: Counter[str],
    actor_margin_by_shop: dict[str, str],
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Normalize B2B shops and quarantine placeholder test/seed shops."""
    clean_rows: list[dict[str, str]] = []
    quarantine: list[dict[str, str]] = []

    for row in shop_rows:
        sid = row["shop_id"]
        name = normalize_text(row["name"])
        raw_country = row["country"]
        raw_region = normalize_text(row["region"])
        lower_name = name.lower()

        if (
            "test shop" in lower_name
            or re.fullmatch(r"boutique\d+", lower_name) is not None
            or raw_country.lower() == "pays"
            or raw_region.lower().startswith("région ")
        ):
            quarantine.append(
                _quarantine_entry(
                    "shops",
                    sid,
                    name,
                    "TEST_SEED_SHOP",
                    f"type={row['type']}; country={raw_country}; region={raw_region}",
                )
            )
            continue

        raw_type = row["type"]
        norm_type = SHOP_TYPE_MAP.get(raw_type.lower(), raw_type.upper())
        norm_country = _normalize_country(raw_country)
        code_erp = row["code_erp"]
        order_cnt = orders_child_counts.get(sid, 0)

        flags: list[str] = []
        if raw_type.lower() == "store" and norm_country == "Tunisia":
            flags.append("NORMALIZED_TYPE_FROM_STORE")
        if raw_country != norm_country and raw_country != "":
            flags.append("NORMALIZED_COUNTRY_CASING")
        if norm_type in {"RETAIL_STORE", "VIRTUAL_STORE"} and not code_erp:
            flags.append("MISSING_SHOP_CODE_ERP")
        if not row["surface"]:
            flags.append("MISSING_KPI_METADATA")

        clean_rows.append(
            {
                "shop_id": sid,
                "shop_document_id": row["document_id"],
                "shop_name": name,
                "shop_type_raw": raw_type,
                "shop_type_normalized": norm_type,
                "code_erp": code_erp,
                "country": norm_country,
                "region": raw_region.upper() if raw_region else "",
                "is_active": normalize_bool(row["is_active"]),
                "brand_id": row["lnk_brand_id"] or row["raw_brand_id"],
                "margin_coeff_observed": actor_margin_by_shop.get(sid, ""),
                "child_orders_count": str(order_cnt),
                "has_orders_in_window": "true" if order_cnt > 0 else "false",
                "created_at": normalize_timestamp(row["created_at"]),
                "updated_at": normalize_timestamp(row["updated_at"]),
                "data_quality_flags": "|".join(flags) if flags else "OK",
            }
        )

    return clean_rows, quarantine


def clean_depots(
    depot_rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Keep authentic depots, append derived ERP source depots, quarantine Faker seeds."""
    clean_rows: list[dict[str, str]] = []
    quarantine: list[dict[str, str]] = []

    for row in depot_rows:
        did = row["depot_id"]
        name = normalize_text(row["name"])
        desc = normalize_text(row["description"])
        blob = f"{name} {row['code']} {desc}".lower()

        if any(marker in blob for marker in FAKER_DEPOT_MARKERS):
            quarantine.append(
                _quarantine_entry(
                    "depots",
                    did,
                    row["code"] or name,
                    "FAKER_LOREM_IPSUM_SEED",
                    f"name={name}; country={row['country']}; region={row['region']}",
                )
            )
            continue

        if row["country"].lower() == "pays" or row["region"].lower().startswith("région "):
            quarantine.append(
                _quarantine_entry(
                    "depots",
                    did,
                    name,
                    "TEST_SEED_DEPOT",
                    f"country={row['country']}; region={row['region']}",
                )
            )
            continue

        clean_rows.append(
            {
                "depot_id": did,
                "depot_code": row["code"].upper(),
                "depot_name": name,
                "depot_type": row["type"].upper(),
                "country": _normalize_country(row["country"]),
                "region": normalize_text(row["region"]).upper(),
                "is_active": normalize_bool(row["is_active"]),
                "min_threshold": row["min"],
                "max_threshold": row["max"],
                "record_origin": "STRAPI_DEPOTS_TABLE",
                "description": desc,
                "created_at": normalize_timestamp(row["created_at"]),
                "updated_at": normalize_timestamp(row["updated_at"]),
            }
        )

    # Append authoritative fulfillment source depots observed across order_items & variations
    for source_code, depot_label in ORDER_SOURCE_DEPOT_MAP.items():
        mode_desc = (
            "Bulk pack warehouse (colis mode; maps to stock_physical_150)"
            if source_code == "150"
            else "Piece replenishment warehouse (reassort mode; maps to stock_physical_111)"
        )
        clean_rows.append(
            {
                "depot_id": f"SRC_{source_code}",
                "depot_code": source_code,
                "depot_name": depot_label,
                "depot_type": "FULFILLMENT_SOURCE",
                "country": "Tunisia",
                "region": "",
                "is_active": "true",
                "min_threshold": "",
                "max_threshold": "",
                "record_origin": "DERIVED_FROM_ORDER_ITEMS_SOURCE",
                "description": mode_desc,
                "created_at": "",
                "updated_at": "",
            }
        )

    return clean_rows, quarantine


def clean_order_statuses(status_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Separate active PLATFORM B2B workflow states from legacy states and flag duplicates."""
    erp_counts = Counter(r["code_erp"] for r in status_rows if r["code_erp"])
    clean_rows: list[dict[str, str]] = []

    for row in status_rows:
        sid = row["order_status_id"]
        src = row["source"].upper()
        workflow_track = (
            "PLATFORM_B2B" if src == "PLATFORM" or sid == "56" else "LEGACY_ECOM_OR_PAYMENT"
        )
        flags: list[str] = []
        if row["code_erp"] and erp_counts[row["code_erp"]] > 1:
            flags.append("DUPLICATE_CODE_ERP")
        if (
            workflow_track == "LEGACY_ECOM_OR_PAYMENT"
            and normalize_bool(row["is_final"]) == "false"
        ):
            flags.append("LEGACY_NON_TERMINAL_FLAG")

        clean_rows.append(
            {
                "order_status_id": sid,
                "document_id": row["document_id"],
                "status_name": normalize_text(row["name"]),
                "system_code": row["system_code"],
                "code_erp": row["code_erp"],
                "source": src or "LEGACY_NULL",
                "workflow_track": workflow_track,
                "sort_order": row["sort_order"],
                "is_active": normalize_bool(row["is_active"]),
                "is_initial": normalize_bool(row["is_initial"]),
                "is_final": normalize_bool(row["is_final"]),
                "is_cancelled": normalize_bool(row["is_cancelled"]),
                "allows_modification": normalize_bool(row["allows_modification"]),
                "notify_customer": normalize_bool(row["notify_customer"]),
                "data_quality_flags": "|".join(flags) if flags else "OK",
            }
        )

    return clean_rows


def clean_actors(
    actor_rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict[str, str]]:
    """Normalize non-PII B2B actor-shop profiles and quarantine orphan user_infos."""
    clean_rows: list[dict[str, str]] = []
    quarantine: list[dict[str, str]] = []
    quarantined_ids: set[str] = set()
    margin_by_shop: dict[str, str] = {}
    seen_pairs: set[tuple[str, str]] = set()

    for row in actor_rows:
        ui_id = row["user_info_id"]
        uid = row["user_id"]
        sid = row["shop_id"]

        if not uid:
            if ui_id not in quarantined_ids:
                quarantined_ids.add(ui_id)
                quarantine.append(
                    _quarantine_entry(
                        "user_infos",
                        ui_id,
                        row["document_id"],
                        "ORPHAN_NO_USER_ID",
                        f"margin_coeff={row['margin_coeff']}; company_type={row['company_type']}",
                    )
                )
            continue

        pair = (ui_id, sid)
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)

        flags: list[str] = []
        if not sid:
            flags.append("UNASSIGNED_SHOP")
        if not row["company_type"]:
            flags.append("MISSING_COMPANY_TYPE")
        if not row["contract_status"]:
            flags.append("MISSING_CONTRACT_STATUS")

        if sid and row["margin_coeff"] and sid not in margin_by_shop:
            margin_by_shop[sid] = row["margin_coeff"]

        clean_rows.append(
            {
                "user_info_id": ui_id,
                "user_id": uid,
                "shop_id": sid,
                "shop_name": normalize_text(row["shop_name"]),
                "shop_type_normalized": (
                    SHOP_TYPE_MAP.get(row["shop_type"].lower(), row["shop_type"].upper())
                    if row["shop_type"]
                    else ""
                ),
                "shop_code_erp": row["shop_code_erp"],
                "company_type": normalize_text(row["company_type"]),
                "contract_status": row["contract_status"].upper(),
                "margin_coeff": row["margin_coeff"],
                "vat_coeff": row["vat_coeff"],
                "purchase_quota": row["purchase_quota"],
                "sales_quota": row["sales_quota"],
                "language": row["language"].lower(),
                "timezone": row["timezone"],
                "created_at": normalize_timestamp(row["created_at"]),
                "updated_at": normalize_timestamp(row["updated_at"]),
                "data_quality_flags": "|".join(flags) if flags else "OK",
            }
        )

    return clean_rows, quarantine, margin_by_shop


def clean_categories_and_product_map(
    category_rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], dict[str, dict[str, str]]]:
    """Reconstruct category tree paths and map non-placeholder paths to each product_id."""
    cat_meta: dict[str, dict[str, str]] = {}
    parent_by_cat: dict[str, str] = {}
    prods_per_cat: dict[str, set[str]] = defaultdict(set)
    cats_per_prod: dict[str, list[tuple[float, str]]] = defaultdict(list)
    seen_cat_prod: set[tuple[str, str]] = set()

    for row in category_rows:
        cid = row["category_id"]
        if cid not in cat_meta:
            cat_meta[cid] = {
                "category_id": cid,
                "document_id": row["category_document_id"],
                "category_name": normalize_text(row["category_name"]),
                "original_code": row["original_code"],
                "slug": row["slug"],
                "category_status": normalize_bool(row["category_status"]),
                "is_parent": normalize_bool(row["is_parent"]),
                "sort_order": row["sort_order"],
            }
        if row["link_category_id"] and row["link_inv_category_id"]:
            parent_by_cat[row["link_category_id"]] = row["link_inv_category_id"]
        pid = row["product_id"]
        if pid and (cid, pid) not in seen_cat_prod:
            seen_cat_prod.add((cid, pid))
            prods_per_cat[cid].add(pid)
            ord_val = float(row["category_ord"] or 9999.0)
            cats_per_prod[pid].append((ord_val, cid))

    def build_path(cid: str) -> tuple[list[str], str]:
        chain: list[str] = []
        visited: set[str] = set()
        curr = cid
        while curr and curr not in visited and curr in cat_meta:
            visited.add(curr)
            chain.append(cat_meta[curr]["category_name"])
            curr = parent_by_cat.get(curr, "")
        ordered = list(reversed(chain))
        return ordered, ordered[0] if ordered else ""

    clean_cats: list[dict[str, str]] = []
    full_path_by_id: dict[str, str] = {}
    root_by_id: dict[str, str] = {}
    for cid, meta in sorted(cat_meta.items(), key=lambda x: int(x[0])):
        chain, root_name = build_path(cid)
        path_str = " > ".join(chain)
        full_path_by_id[cid] = path_str
        root_by_id[cid] = root_name
        is_placeholder = meta["category_name"].lower() == "afficher tout"
        prod_cnt = len(prods_per_cat.get(cid, set()))

        flags: list[str] = []
        if cid == "1" and meta["category_status"] == "false":
            flags.append("INACTIVE_ROOT_CATEGORY_WITH_CHILDREN")
        if is_placeholder:
            flags.append("UI_NAVIGATION_PLACEHOLDER")
        elif prod_cnt == 0 and meta["is_parent"] == "false":
            flags.append("UNUSED_LEAF_CATEGORY")

        clean_cats.append(
            {
                "category_id": cid,
                "category_document_id": meta["document_id"],
                "category_name": meta["category_name"],
                "parent_category_id": parent_by_cat.get(cid, ""),
                "tree_depth": str(len(chain)),
                "root_category": root_name,
                "full_path": path_str,
                "original_code": meta["original_code"],
                "slug": meta["slug"],
                "category_status": meta["category_status"],
                "is_parent": meta["is_parent"],
                "is_ui_placeholder": "true" if is_placeholder else "false",
                "linked_products_count": str(prod_cnt),
                "data_quality_flags": "|".join(flags) if flags else "OK",
            }
        )

    prod_cat_summary: dict[str, dict[str, str]] = {}
    for pid, cat_entries in cats_per_prod.items():
        ordered_cids = [cid for _, cid in sorted(cat_entries, key=lambda x: (x[0], int(x[1])))]
        non_placeholder_paths: list[str] = []
        for cid in ordered_cids:
            if cat_meta[cid]["category_name"].lower() != "afficher tout":
                p_str = full_path_by_id[cid]
                if p_str not in non_placeholder_paths:
                    non_placeholder_paths.append(p_str)
        # Keep deepest specific paths first for primary assignment
        deepest = sorted(
            non_placeholder_paths,
            key=lambda p: (-p.count(">"), -len(p), p),
        )
        root_name = (
            deepest[0].split(" > ", 1)[0] if deepest else root_by_id.get(ordered_cids[0], "")
        )
        prod_cat_summary[pid] = {
            "category_root": root_name,
            "primary_category_path": deepest[0] if deepest else "",
            "all_category_paths": " | ".join(non_placeholder_paths),
            "category_links_count": str(len(ordered_cids)),
        }

    return clean_cats, prod_cat_summary


def enrich_catalog_products(
    products_clean: list[dict[str, str]],
    ownership_rows: list[dict[str, str]],
    prod_cat_summary: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    """Enrich clean catalog products with brand, domain, owner shop, season, and categories."""
    ownership_by_id = {r["product_id"]: r for r in ownership_rows}
    enriched: list[dict[str, str]] = []

    for prod in products_clean:
        pid = prod["product_id"]
        own = ownership_by_id.get(pid, {})
        cat_info = prod_cat_summary.get(pid, {})
        season_group, season_year, season_type = parse_season_code(own.get("code_saison", ""))

        flags: list[str] = []
        if not own:
            flags.append("MISSING_OWNERSHIP_LINK")
        elif own.get("brand_name") != "BARSHA":
            flags.append("OWNER_BRAND_OUTLIER_TO_VALIDATE")
        if own and not own.get("saison_id"):
            flags.append("NO_SAISON_LINK")
        if not cat_info:
            flags.append("NO_CATEGORY_LINK")

        enriched.append(
            {
                **prod,
                "owner_shop_id": own.get("owner_shop_id", ""),
                "owner_shop_name": normalize_text(own.get("owner_shop_name", "")),
                "owner_shop_type": own.get("owner_shop_type", ""),
                "brand_id": own.get("brand_id", ""),
                "brand_name": own.get("brand_name", ""),
                "domain_id": own.get("domain_id", ""),
                "domain_name": own.get("domain_name", ""),
                "saison_id": own.get("saison_id", ""),
                "code_saison": own.get("code_saison", ""),
                "lib_saison": normalize_text(own.get("lib_saison", "")),
                "saison_group": season_group,
                "saison_year": season_year,
                "saison_collection_type": season_type,
                "saison_active": normalize_bool(own.get("saison_active", "")),
                "category_root": cat_info.get("category_root", ""),
                "primary_category_path": cat_info.get("primary_category_path", ""),
                "all_category_paths": cat_info.get("all_category_paths", ""),
                "category_links_count": cat_info.get("category_links_count", "0"),
                "b2b_enrichment_flags": "|".join(flags) if flags else "OK",
            }
        )

    return enriched


def _classify_order_split(order_number: str, has_parent: bool) -> str:
    """Derive structural role of an order row from parent linkage and suffix."""
    if not has_parent:
        return "ROOT_PARENT"
    suffix = order_number.rsplit("-", 1)[-1]
    if suffix == "HOLD":
        return "STOCK_SPLIT_HOLD"
    if suffix == "PHYS":
        return "STOCK_SPLIT_PHYS"
    if re.fullmatch(r"M\d+", suffix):
        return "STORE_SPLIT_LEAF"
    return "CHILD_OTHER"


def clean_orders_items_and_histories(
    orders_rows: list[dict[str, str]],
    diag_rows: list[dict[str, str]],
    item_rows: list[dict[str, str]],
    history_rows: list[dict[str, str]],
    shop_by_id: dict[str, dict[str, str]],
    enriched_prod_by_id: dict[str, dict[str, str]],
    vars_by_ean: dict[str, list[dict[str, str]]],
) -> tuple[
    list[dict[str, str]],
    list[dict[str, str]],
    list[dict[str, str]],
    list[dict[str, str]],
]:
    """Clean, unify, and link orders, ERP diagnostics, items, and status histories."""
    diag_by_id = {r["order_id"]: r for r in diag_rows}
    quarantine: list[dict[str, str]] = []

    # 1. Identify test orders and duplicate parent order numbers before building lookups
    excluded_order_ids: set[str] = set()
    valid_raw_orders: list[dict[str, str]] = []
    for row in orders_rows:
        oid = row["order_id"]
        if "TEST" in row["order_number"].upper():
            excluded_order_ids.add(oid)
            quarantine.append(
                _quarantine_entry(
                    "orders",
                    oid,
                    row["order_number"],
                    "TEST_ORDER_IN_PRODUCTION",
                    f"status={row['status_name']}; total={row['total']}",
                )
            )
            continue
        valid_raw_orders.append(row)

    order_num_counts = Counter(r["order_number"] for r in valid_raw_orders)
    valid_order_ids = {r["order_id"] for r in valid_raw_orders}

    # 2. Clean order_items first so verified leaf totals & retail values roll up to orders
    clean_items: list[dict[str, str]] = []
    leaf_wholesale_sum: defaultdict[str, float] = defaultdict(float)
    leaf_retail_sum: defaultdict[str, float] = defaultdict(float)
    leaf_units_sum: defaultdict[str, int] = defaultdict(int)
    raw_order_by_id = {r["order_id"]: r for r in valid_raw_orders}

    for item in item_rows:
        iid = item["order_item_id"]
        oid = item["lnk_order_id"]
        if not oid:
            quarantine.append(
                _quarantine_entry(
                    "order_items",
                    iid,
                    item["product_sku"],
                    "ORPHAN_DELETED_PARENT_ORDER",
                    f"raw_order_id={item['raw_order_id']}; ean={item['ean_13']}; "
                    f"qty={item['quantity']}; total={item['total']}",
                )
            )
            continue
        if oid in excluded_order_ids or oid not in valid_order_ids:
            quarantine.append(
                _quarantine_entry(
                    "order_items",
                    iid,
                    item["product_sku"],
                    "EXCLUDED_OR_MISSING_ORDER_FK",
                    f"lnk_order_id={oid}; total={item['total']}",
                )
            )
            continue

        ean = item["ean_13"]
        unit_price = float(item["price"] or 0.0)
        if not ean or unit_price <= 0.0:
            quarantine.append(
                _quarantine_entry(
                    "order_items",
                    iid,
                    item["product_sku"],
                    "MISSING_EAN13_AND_ZERO_PRICE",
                    f"order_id={oid}; qty={item['quantity']}; price={item['price']}",
                )
            )
            continue

        ord_row = raw_order_by_id[oid]
        prod = enriched_prod_by_id.get(item["lnk_product_id"], {})
        var_matches = vars_by_ean.get(ean, [])
        var = var_matches[0] if len(var_matches) == 1 else {}
        shop = shop_by_id.get(ord_row["shop_id"], {})
        diag = diag_by_id.get(oid, {})

        qty = int(float(item["quantity"] or 0))
        line_total = float(item["total"] or 0.0)
        curr_retail = float(prod.get("current_price_tnd") or 0.0)
        retail_line_value = curr_retail * qty if curr_retail > 0.0 else 0.0

        leaf_wholesale_sum[oid] += line_total
        leaf_retail_sum[oid] += retail_line_value
        leaf_units_sum[oid] += qty

        clean_items.append(
            {
                "order_item_id": iid,
                "order_item_document_id": item["document_id"],
                "order_id": oid,
                "order_number": ord_row["order_number"],
                "parent_order_id": ord_row["parent_order_id"],
                "shop_id": ord_row["shop_id"],
                "shop_name": shop.get("shop_name", ""),
                "shop_code_erp": shop.get("code_erp", ""),
                "erp_customer_code_snapshot": diag.get("erp_customer_code_snapshot", ""),
                "order_status_name": normalize_text(ord_row["status_name"]),
                "synced_to_erp": normalize_bool(diag.get("synced_to_erp", "")),
                "erp_id": ord_row["erp_id"],
                "product_id": item["lnk_product_id"],
                "variation_id": var.get("variation_id", ""),
                "parent_sku": item["product_sku"],
                "ean_13": ean,
                "product_name": normalize_text(item["product_name"]),
                "color": item["color"].upper(),
                "size": item["size"].upper(),
                "brand_name": prod.get("brand_name", ""),
                "famille": prod.get("famille", ""),
                "code_saison": prod.get("code_saison", ""),
                "serie_type": item["serie_type"],
                "order_mode": item["order_mode"].lower(),
                "source_depot_code": item["source"],
                "b2b_fulfillment_depot": ORDER_SOURCE_DEPOT_MAP.get(item["source"], ""),
                "quantity": str(qty),
                "qty_colis": item["qty_colis"],
                "qty_reassort": item["qty_reassort"],
                "unit_price_tnd": f"{unit_price:.2f}",
                "catalog_current_price_tnd": prod.get("current_price_tnd", ""),
                "catalog_prix_negoce_tnd": prod.get("prix_negoce_tnd", ""),
                "discount_pct": item["discount"],
                "tax_tnd": item["tax"],
                "line_total_tnd": f"{line_total:.2f}",
                "retail_line_value_tnd": f"{retail_line_value:.2f}",
                "currency": item["purchase_currency"],
                "created_at": normalize_timestamp(item["created_at"]),
                "updated_at": normalize_timestamp(item["updated_at"]),
            }
        )

    # 3. Clean orders and combine with Query 5 diagnostics + item rollups
    clean_orders: list[dict[str, str]] = []
    for row in valid_raw_orders:
        oid = row["order_id"]
        has_parent = row["parent_order_id"] != ""
        tier = "LEAF_CHILD" if has_parent else "ROOT"
        split_role = _classify_order_split(row["order_number"], has_parent)
        diag = diag_by_id.get(oid, {})
        shop = shop_by_id.get(row["shop_id"], {})

        is_dup_num = order_num_counts[row["order_number"]] > 1
        flags: list[str] = []
        if is_dup_num:
            flags.append("DUPLICATE_ORDER_NUMBER_CONCURRENCY")
            quarantine.append(
                _quarantine_entry(
                    "orders_concurrency_audit",
                    oid,
                    row["order_number"],
                    "DUPLICATE_ORDER_NUMBER_CONCURRENCY",
                    f"created_at={row['created_at']}; total={row['total']}; "
                    "kept_in_orders_for_fk_integrity=true",
                )
            )
        if has_parent and row["total_before_reduction"]:
            flags.append("CHILD_COPIES_PARENT_RETAIL_HEADER")

        c_dt = _parse_iso_dt(row["created_at"])
        req_dt = _parse_iso_dt(row["approval_requested_at"])
        app_dt = _parse_iso_dt(row["approved_at"])
        sync_dt = _parse_iso_dt(diag.get("erp_sync_date", ""))

        app_mins = f"{(app_dt - req_dt).total_seconds() / 60.0:.2f}" if (req_dt and app_dt) else ""
        sync_secs = f"{(sync_dt - c_dt).total_seconds():.2f}" if (c_dt and sync_dt) else ""

        # Keep true retail value only once per hierarchy: sum of line retail for leaves
        leaf_retail = leaf_retail_sum.get(oid, 0.0)
        corrected_retail_str = f"{leaf_retail:.2f}" if has_parent else row["total_before_reduction"]

        clean_orders.append(
            {
                "order_id": oid,
                "order_document_id": row["order_document_id"],
                "order_number": row["order_number"],
                "parent_order_id": row["parent_order_id"],
                "order_tier": tier,
                "split_role": split_role,
                "is_analytics_leaf": "true" if has_parent else "false",
                "is_duplicate_order_number": "true" if is_dup_num else "false",
                "shop_id": row["shop_id"],
                "shop_name": shop.get("shop_name", ""),
                "shop_code_erp": shop.get("code_erp", ""),
                "erp_customer_code_snapshot": diag.get("erp_customer_code_snapshot", ""),
                "ostatus": row["ostatus"],
                "status_name": normalize_text(row["status_name"]),
                "status_code_erp": row["status_code_erp"],
                "is_initial": normalize_bool(row["is_initial"]),
                "is_final": normalize_bool(row["is_final"]),
                "is_cancelled": normalize_bool(row["is_cancelled"]),
                "approval_status": row["approval_status"],
                "approval_comment": normalize_text(diag.get("approval_comment", "")),
                "split_by_stock": normalize_bool(row["split_by_stock"]),
                "stock_hold_reason": row["stock_hold_reason"],
                "synced_to_erp": normalize_bool(diag.get("synced_to_erp", "")),
                "erp_sync_status": row["erp_sync_status"],
                "erp_id": row["erp_id"],
                "erp_sync_attempts": diag.get("erp_sync_attempts", ""),
                "erp_last_error": normalize_text(diag.get("erp_last_error", "")),
                "invoice_id": diag.get("invoice_id", ""),
                "has_product_discrepancy": normalize_bool(
                    diag.get("has_product_discrepancy", row["has_product_discrepancy"])
                ),
                "discrepancy_details": normalize_text(diag.get("discrepancy_details", "")),
                "currency": row["currency"],
                "subtotal_tnd": row["subtotal"],
                "tax_tnd": row["tax"],
                "shipping_tnd": row["shipping"],
                "reduction_tnd": row["reduction"],
                "total_tnd": row["total"],
                "total_before_reduction_raw_tnd": row["total_before_reduction"],
                "corrected_retail_value_tnd": corrected_retail_str,
                "leaf_items_units": str(leaf_units_sum.get(oid, 0)) if has_parent else "0",
                "leaf_items_total_tnd": (
                    f"{leaf_wholesale_sum.get(oid, 0.0):.2f}" if has_parent else "0.00"
                ),
                "created_at": normalize_timestamp(row["created_at"]),
                "updated_at": normalize_timestamp(row["updated_at"]),
                "approval_requested_at": normalize_timestamp(row["approval_requested_at"]),
                "approved_at": normalize_timestamp(row["approved_at"]),
                "erp_sync_date": normalize_timestamp(diag.get("erp_sync_date", "")),
                "approval_duration_minutes": app_mins,
                "erp_sync_lag_seconds": sync_secs,
                "data_quality_flags": "|".join(flags) if flags else "OK",
            }
        )

    # 4. Clean order_status_histories
    clean_histories: list[dict[str, str]] = []
    for hrow in history_rows:
        hid = hrow["history_id"]
        oid = hrow["order_id"]
        if not oid:
            quarantine.append(
                _quarantine_entry(
                    "order_status_histories",
                    hid,
                    hrow["order_status_id"],
                    "ORPHAN_DELETED_PARENT_ORDER",
                    f"status={hrow['status_name']}; date_modif={hrow['date_modif']}",
                )
            )
            continue
        if oid in excluded_order_ids or oid not in valid_order_ids:
            quarantine.append(
                _quarantine_entry(
                    "order_status_histories",
                    hid,
                    oid,
                    "CASCADE_EXCLUDED_TEST_ORDER",
                    f"status={hrow['status_name']}; date_modif={hrow['date_modif']}",
                )
            )
            continue

        ord_row = raw_order_by_id[oid]
        clean_histories.append(
            {
                "history_id": hid,
                "order_id": oid,
                "order_number": ord_row["order_number"],
                "shop_id": ord_row["shop_id"],
                "order_status_id": hrow["order_status_id"],
                "status_name": normalize_text(hrow["status_name"]),
                "is_initial": normalize_bool(hrow["is_initial"]),
                "is_final": normalize_bool(hrow["is_final"]),
                "is_cancelled": normalize_bool(hrow["is_cancelled"]),
                "date_modif": normalize_timestamp(hrow["date_modif"]),
                "created_at": normalize_timestamp(hrow["created_at"]),
                "comment": normalize_text(hrow["comment"]),
            }
        )

    return clean_orders, clean_items, clean_histories, quarantine


def run_b2b_etl(paths: B2BIntakePaths) -> B2BETLStats:
    """Execute end-to-end B2B cleaning, enrichment, linkage, and CSV serialization."""
    catalog_quarantine_rows: list[dict[str, str]] = []
    if (
        paths.products_clean_csv is not None
        and paths.variations_clean_csv is not None
        and paths.products_clean_csv.exists()
        and paths.variations_clean_csv.exists()
    ):
        products_clean = _read_csv_dicts(paths.products_clean_csv)
        variations_clean = _read_csv_dicts(paths.variations_clean_csv)
    elif paths.catalog_xlsx_path is not None and paths.variation_parent_link_csv is not None:
        products_clean, variations_clean, catalog_quarantine_rows, *_ = load_repaired_catalog(
            paths.catalog_xlsx_path,
            paths.variation_parent_link_csv,
        )
    else:
        raise FileNotFoundError(
            "Either cleaned catalog CSVs or raw XLSX + parent link CSV paths must exist."
        )

    ownership_rows = _read_csv_dicts(paths.catalog_ownership_csv)
    category_rows = _read_csv_dicts(paths.categories_csv)
    shop_rows = _read_csv_dicts(paths.shops_csv)
    depot_rows = _read_csv_dicts(paths.depots_csv)
    status_rows = _read_csv_dicts(paths.order_statuses_csv)
    actor_rows = _read_csv_dicts(paths.actors_csv)
    orders_rows = _read_csv_dicts(paths.orders_csv)
    diag_rows = _read_csv_dicts(paths.orders_diagnostics_csv)
    item_rows = _read_csv_dicts(paths.order_items_csv)
    history_rows = _read_csv_dicts(paths.order_histories_csv)

    clean_cats, prod_cat_summary = clean_categories_and_product_map(category_rows)
    enriched_products = enrich_catalog_products(products_clean, ownership_rows, prod_cat_summary)
    enriched_prod_by_id = {p["product_id"]: p for p in enriched_products}

    vars_by_ean: defaultdict[str, list[dict[str, str]]] = defaultdict(list)
    for var_row in variations_clean:
        if var_row.get("ean_13"):
            vars_by_ean[var_row["ean_13"]].append(var_row)

    clean_actor_rows, actor_quarantine, margin_by_shop = clean_actors(actor_rows)
    child_order_counts = Counter(
        r["shop_id"] for r in orders_rows if r["parent_order_id"] and r["shop_id"]
    )
    clean_shop_rows, shop_quarantine = clean_shops(shop_rows, child_order_counts, margin_by_shop)
    shop_by_id = {s["shop_id"]: s for s in clean_shop_rows}

    clean_depot_rows, depot_quarantine = clean_depots(depot_rows)
    clean_status_rows = clean_order_statuses(status_rows)

    clean_orders, clean_items, clean_histories, tx_quarantine = clean_orders_items_and_histories(
        orders_rows=orders_rows,
        diag_rows=diag_rows,
        item_rows=item_rows,
        history_rows=history_rows,
        shop_by_id=shop_by_id,
        enriched_prod_by_id=enriched_prod_by_id,
        vars_by_ean=vars_by_ean,
    )

    all_quarantine = actor_quarantine + shop_quarantine + depot_quarantine + tx_quarantine

    outputs: list[tuple[Path, list[dict[str, str]]]] = [
        (paths.processed_dir / "products_b2b_enriched.csv", enriched_products),
        (paths.processed_dir / "products_variations_b2b_clean.csv", variations_clean),
        (paths.processed_dir / "categories_b2b_clean.csv", clean_cats),
        (paths.processed_dir / "shops_b2b_clean.csv", clean_shop_rows),
        (paths.processed_dir / "depots_b2b_clean.csv", clean_depot_rows),
        (paths.processed_dir / "order_statuses_b2b_clean.csv", clean_status_rows),
        (paths.processed_dir / "actors_b2b_clean.csv", clean_actor_rows),
        (paths.processed_dir / "orders_b2b_clean.csv", clean_orders),
        (paths.processed_dir / "order_items_b2b_clean.csv", clean_items),
        (paths.processed_dir / "order_status_histories_b2b_clean.csv", clean_histories),
        (paths.quarantine_dir / "b2b_quarantine_records.csv", all_quarantine),
    ]
    if catalog_quarantine_rows:
        outputs.append(
            (paths.quarantine_dir / "zen_quarantine_records.csv", catalog_quarantine_rows)
        )
    for out_path, rows in outputs:
        fieldnames = list(rows[0].keys()) if rows else []
        if fieldnames:
            _write_csv_dicts(out_path, rows, fieldnames)

    leaf_orders = [o for o in clean_orders if o["is_analytics_leaf"] == "true"]
    orders_quar_cnt = sum(1 for q in tx_quarantine if q["quarantine_source"] == "orders")
    items_quar_cnt = sum(1 for q in tx_quarantine if q["quarantine_source"] == "order_items")
    hist_quar_cnt = sum(
        1 for q in tx_quarantine if q["quarantine_source"] == "order_status_histories"
    )
    dup_ord_cnt = sum(1 for o in clean_orders if o["is_duplicate_order_number"] == "true")

    return B2BETLStats(
        products_enriched_count=len(enriched_products),
        categories_clean_count=len(clean_cats),
        shops_clean_count=len(clean_shop_rows),
        shops_quarantined_count=len(shop_quarantine),
        depots_clean_count=len(clean_depot_rows),
        depots_quarantined_count=len(depot_quarantine),
        order_statuses_clean_count=len(clean_status_rows),
        actors_clean_rows_count=len(clean_actor_rows),
        actors_quarantined_count=len(actor_quarantine),
        orders_clean_count=len(clean_orders),
        orders_leaf_count=len(leaf_orders),
        orders_root_count=len(clean_orders) - len(leaf_orders),
        duplicate_order_number_rows_count=dup_ord_cnt,
        orders_quarantined_count=orders_quar_cnt,
        order_items_clean_count=len(clean_items),
        order_items_quarantined_count=items_quar_cnt,
        order_histories_clean_count=len(clean_histories),
        order_histories_quarantined_count=hist_quar_cnt,
        leaf_orders_total_tnd=round(sum(float(o["total_tnd"] or 0.0) for o in leaf_orders), 2),
        clean_order_items_total_tnd=round(
            sum(float(i["line_total_tnd"] or 0.0) for i in clean_items), 2
        ),
        quarantine_total_rows=len(all_quarantine),
    )


def default_paths(root: Path) -> B2BIntakePaths:
    """Resolve canonical default B2B intake and output file paths."""
    intake = root / "data" / "intake"
    processed = root / "data" / "processed"
    quarantine = root / "data" / "quarantine"
    return B2BIntakePaths(
        catalog_ownership_csv=intake / "Catalog Ownership, Brand, Domain & Season Links.csv",
        categories_csv=intake / "Category Hierarchy & Product-Category Links.csv",
        shops_csv=intake / "data-1794395420392.csv",
        depots_csv=intake / "Depots.csv",
        order_statuses_csv=intake / "Full Workflow order_statuses State Machine.csv",
        actors_csv=intake / "Non-PII Actor Profiles, Quotas & MarginVAT Coefficients.csv",
        orders_csv=intake / "data-1794395392226.csv",
        orders_diagnostics_csv=intake / "data-1794403962465.csv",
        order_items_csv=intake / "data-1794395406170.csv",
        order_histories_csv=intake / "data-1794395434741.csv",
        processed_dir=processed,
        quarantine_dir=quarantine,
        catalog_xlsx_path=intake / "products + variations.xlsx",
        variation_parent_link_csv=intake / "product_variations_parent_product_lnk.csv",
    )


def main() -> None:
    """CLI entrypoint for B2B ETL normalization, linking, and quarantine."""
    root = Path(__file__).resolve().parent.parent
    stats = run_b2b_etl(default_paths(root))
    print(json.dumps(stats.__dict__, indent=2))


if __name__ == "__main__":
    main()
