"""Deterministic B2B catalog health and store replenishment operations diagnostics.

Computes actionable operational KPIs directly from normalized CSV exports in data/processed/
without introducing synthetic rows or unverified assumptions.
"""

from __future__ import annotations

import csv
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from pydantic import BaseModel


class CatalogAnomalyItem(BaseModel):
    """Actionable product/variation anomaly surfaced for merchandising cleanup."""

    product_id: str
    parent_sku: str
    title: str
    famille: str
    current_price_tnd: float
    prix_negoce_tnd: float
    gross_margin_pct: float
    status: str


class CatalogHealthReport(BaseModel):
    """Aggregate catalog pricing, stock availability, and quality defect report."""

    total_products: int
    active_products: int
    inactive_products: int
    total_variations: int
    sellable_consistent_variations: int
    instock_variations: int
    outofstock_variations: int
    total_physical_units_depot_150: int
    total_physical_units_depot_111: int
    gross_margin_min_pct: float
    gross_margin_avg_pct: float
    gross_margin_max_pct: float
    negative_margin_products_count: int
    top_negative_margin_skus: list[CatalogAnomalyItem]
    variation_quality_flag_counts: dict[str, int]
    product_family_counts: dict[str, int]


class StoreOrderOperationsSummary(BaseModel):
    """Per-store B2B order execution, stock-split, and fulfillment volume summary."""

    shop_id: str
    shop_name: str
    code_erp: str
    leaf_orders: int
    erp_synced: int
    on_hold_stock: int
    rejected: int
    ordered_units: int
    total_tnd: float


class OrderedSkuSummary(BaseModel):
    """Top ordered parent SKU summary across B2B store replenishment lines."""

    parent_sku: str
    title: str
    famille: str
    ordered_units: int
    total_tnd: float
    colis_units: int
    reassort_units: int


class B2BOperationsReport(BaseModel):
    """Complete B2B order workflow, depot split, approval latency, and store KPI summary."""

    clean_root_orders: int
    clean_leaf_orders: int
    duplicate_order_number_rows: int
    date_window_start: str
    date_window_end: str
    total_ordered_units: int
    total_wholesale_tnd: float
    unique_skus_ordered: int
    unique_eans_ordered: int
    erp_synced_leaf_count: int
    stock_hold_leaf_count: int
    master_rejected_leaf_count: int
    pending_master_leaf_count: int
    colis_lines_count: int
    reassort_lines_count: int
    median_master_approval_minutes: float | None
    median_erp_sync_seconds: float | None
    store_summaries: list[StoreOrderOperationsSummary]
    family_units_mix: dict[str, int]
    top_ordered_skus: list[OrderedSkuSummary]


def _load_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Required processed dataset not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def build_catalog_health_report(processed_dir: Path) -> CatalogHealthReport:
    """Analyze clean B2B products and variations for margins, stock, and quality flags."""
    prods = _load_csv(processed_dir / "products_b2b_enriched.csv")
    variations = _load_csv(processed_dir / "products_variations_b2b_clean.csv")

    margins: list[float] = []
    neg_items: list[CatalogAnomalyItem] = []
    for p in prods:
        curr = float(p.get("current_price_tnd") or 0.0)
        negoce = float(p.get("prix_negoce_tnd") or 0.0)
        if curr > 0.0 and negoce > 0.0:
            pct = ((curr - negoce) / curr) * 100.0
            margins.append(pct)
            if pct < 0.0:
                neg_items.append(
                    CatalogAnomalyItem(
                        product_id=p["product_id"],
                        parent_sku=p["parent_sku"],
                        title=p["title"],
                        famille=p["famille"],
                        current_price_tnd=round(curr, 2),
                        prix_negoce_tnd=round(negoce, 2),
                        gross_margin_pct=round(pct, 2),
                        status=p["status"],
                    )
                )

    neg_items.sort(key=lambda x: (x.gross_margin_pct, x.parent_sku))

    flag_counter: Counter[str] = Counter()
    phys_150 = 0
    phys_111 = 0
    sellable = 0
    instock = 0
    outofstock = 0

    for v in variations:
        if v.get("is_sellable_consistent") == "true":
            sellable += 1
        s_status = v.get("stock_status", "")
        if s_status == "INSTOCK":
            instock += 1
        elif s_status == "OUTOFSTOCK":
            outofstock += 1
        phys_150 += int(float(v.get("stock_physical_150") or 0))
        phys_111 += int(float(v.get("stock_physical_111") or 0))
        raw_flags = v.get("data_quality_flags", "OK")
        if raw_flags and raw_flags != "OK":
            for token in raw_flags.split("|"):
                flag_counter[token] += 1

    fam_counts = Counter(p.get("famille", "UNDEFINED") for p in prods)
    active_cnt = sum(1 for p in prods if p.get("status") == "ACTIVE")
    inactive_cnt = sum(1 for p in prods if p.get("status") == "INACTIVE")

    return CatalogHealthReport(
        total_products=len(prods),
        active_products=active_cnt,
        inactive_products=inactive_cnt,
        total_variations=len(variations),
        sellable_consistent_variations=sellable,
        instock_variations=instock,
        outofstock_variations=outofstock,
        total_physical_units_depot_150=phys_150,
        total_physical_units_depot_111=phys_111,
        gross_margin_min_pct=round(min(margins), 1) if margins else 0.0,
        gross_margin_avg_pct=round(sum(margins) / len(margins), 1) if margins else 0.0,
        gross_margin_max_pct=round(max(margins), 1) if margins else 0.0,
        negative_margin_products_count=len(neg_items),
        top_negative_margin_skus=neg_items[:15],
        variation_quality_flag_counts=dict(flag_counter.most_common()),
        product_family_counts=dict(fam_counts.most_common()),
    )


def build_b2b_operations_report(processed_dir: Path) -> B2BOperationsReport:
    """Compute B2B order execution, depot split, approval latency, and top SKUs."""
    orders = _load_csv(processed_dir / "orders_b2b_clean.csv")
    items = _load_csv(processed_dir / "order_items_b2b_clean.csv")

    root_orders = [o for o in orders if o.get("is_analytics_leaf") == "false"]
    leaf_orders = [o for o in orders if o.get("is_analytics_leaf") == "true"]
    dup_rows = sum(1 for o in orders if o.get("is_duplicate_order_number") == "true")

    created_dates = sorted(o["created_at"][:10] for o in orders if o.get("created_at"))
    app_mins = [
        float(o["approval_duration_minutes"]) for o in orders if o.get("approval_duration_minutes")
    ]
    sync_secs = [
        float(o["erp_sync_lag_seconds"]) for o in leaf_orders if o.get("erp_sync_lag_seconds")
    ]

    units_by_order: defaultdict[str, int] = defaultdict(int)
    sku_stats: dict[str, dict[str, float | int | str]] = {}
    fam_units: Counter[str] = Counter()

    for it in items:
        qty = int(float(it.get("quantity") or 0))
        tot = float(it.get("line_total_tnd") or 0.0)
        units_by_order[it["order_id"]] += qty
        fam = it.get("famille", "") or "UNDEFINED"
        fam_units[fam] += qty

        sku = it["parent_sku"]
        if sku not in sku_stats:
            sku_stats[sku] = {
                "parent_sku": sku,
                "title": it.get("product_name", ""),
                "famille": fam,
                "ordered_units": 0,
                "total_tnd": 0.0,
                "colis_units": 0,
                "reassort_units": 0,
            }
        sku_stats[sku]["ordered_units"] = int(sku_stats[sku]["ordered_units"]) + qty
        sku_stats[sku]["total_tnd"] = float(sku_stats[sku]["total_tnd"]) + tot
        if it.get("order_mode") == "colis":
            sku_stats[sku]["colis_units"] = int(sku_stats[sku]["colis_units"]) + qty
        else:
            sku_stats[sku]["reassort_units"] = int(sku_stats[sku]["reassort_units"]) + qty

    store_buckets: dict[str, dict[str, float | int | str]] = {}
    erp_synced_cnt = 0
    hold_cnt = 0
    rejected_cnt = 0
    pending_master_cnt = 0

    for o in leaf_orders:
        sid = o.get("shop_id", "")
        if sid not in store_buckets:
            store_buckets[sid] = {
                "shop_id": sid,
                "shop_name": o.get("shop_name", ""),
                "code_erp": o.get("shop_code_erp", ""),
                "leaf_orders": 0,
                "erp_synced": 0,
                "on_hold_stock": 0,
                "rejected": 0,
                "ordered_units": 0,
                "total_tnd": 0.0,
            }
        b = store_buckets[sid]
        b["leaf_orders"] = int(b["leaf_orders"]) + 1
        b["ordered_units"] = int(b["ordered_units"]) + units_by_order[o["order_id"]]
        b["total_tnd"] = float(b["total_tnd"]) + float(o.get("total_tnd") or 0.0)

        sname = o.get("status_name", "")
        if o.get("synced_to_erp") == "true":
            erp_synced_cnt += 1
            b["erp_synced"] = int(b["erp_synced"]) + 1
        elif o.get("ostatus") == "ON_HOLD_STOCK":
            hold_cnt += 1
            b["on_hold_stock"] = int(b["on_hold_stock"]) + 1
        elif o.get("is_cancelled") == "true":
            rejected_cnt += 1
            b["rejected"] = int(b["rejected"]) + 1
        elif sname == "En attente de validation master":
            pending_master_cnt += 1

    store_summaries = sorted(
        (
            StoreOrderOperationsSummary(
                shop_id=str(b["shop_id"]),
                shop_name=str(b["shop_name"]),
                code_erp=str(b["code_erp"]),
                leaf_orders=int(b["leaf_orders"]),
                erp_synced=int(b["erp_synced"]),
                on_hold_stock=int(b["on_hold_stock"]),
                rejected=int(b["rejected"]),
                ordered_units=int(b["ordered_units"]),
                total_tnd=round(float(b["total_tnd"]), 2),
            )
            for b in store_buckets.values()
        ),
        key=lambda x: (-x.total_tnd, x.shop_id),
    )

    top_skus = sorted(
        (
            OrderedSkuSummary(
                parent_sku=str(s["parent_sku"]),
                title=str(s["title"]),
                famille=str(s["famille"]),
                ordered_units=int(s["ordered_units"]),
                total_tnd=round(float(s["total_tnd"]), 2),
                colis_units=int(s["colis_units"]),
                reassort_units=int(s["reassort_units"]),
            )
            for s in sku_stats.values()
        ),
        key=lambda x: (-x.ordered_units, x.parent_sku),
    )[:15]

    return B2BOperationsReport(
        clean_root_orders=len(root_orders),
        clean_leaf_orders=len(leaf_orders),
        duplicate_order_number_rows=dup_rows,
        date_window_start=created_dates[0] if created_dates else "",
        date_window_end=created_dates[-1] if created_dates else "",
        total_ordered_units=sum(int(float(i.get("quantity") or 0)) for i in items),
        total_wholesale_tnd=round(sum(float(i.get("line_total_tnd") or 0.0) for i in items), 2),
        unique_skus_ordered=len(sku_stats),
        unique_eans_ordered=len({i["ean_13"] for i in items if i.get("ean_13")}),
        erp_synced_leaf_count=erp_synced_cnt,
        stock_hold_leaf_count=hold_cnt,
        master_rejected_leaf_count=rejected_cnt,
        pending_master_leaf_count=pending_master_cnt,
        colis_lines_count=sum(1 for i in items if i.get("order_mode") == "colis"),
        reassort_lines_count=sum(1 for i in items if i.get("order_mode") == "reassort"),
        median_master_approval_minutes=round(statistics.median(app_mins), 2) if app_mins else None,
        median_erp_sync_seconds=round(statistics.median(sync_secs), 2) if sync_secs else None,
        store_summaries=store_summaries,
        family_units_mix=dict(fam_units.most_common()),
        top_ordered_skus=top_skus,
    )
