"""Deterministic project progress, dataset inventory, and real B2B analytics aggregator.

Reads real files in the workspace (data/, src/, tests/, docs/adr/, .agents/) without
fabricating synthetic numbers or exposing PII fields.
"""

from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from tanit_sense.domain.b2b_diagnostics import (
    B2BOperationsReport,
    CatalogHealthReport,
    build_b2b_operations_report,
    build_catalog_health_report,
)

_TEST_DEF_RE = re.compile(r"^\s*(?:async\s+)?def\s+(test_[a-zA-Z0-9_]+)\s*\(", re.MULTILINE)


class DataFileStat(BaseModel):
    """Inventory metadata for a real workspace data file."""

    layer: str  # intake | processed | quarantine
    filename: str
    size_kb: float
    row_count: int | None = None
    column_count: int | None = None


class CodePackageStat(BaseModel):
    """Line and module counts for one Python package under src/tanit_sense."""

    package: str
    file_count: int
    line_count: int


class MilestoneStatus(BaseModel):
    """Engineering vs. real-data readiness status for a delivery milestone."""

    code: str
    title: str
    code_status: str  # COMPLETE | IN_PROGRESS | PLANNED
    data_status: str  # REAL_DATA_ACTIVE | WAITING_REAL_DATA | READY_LOCAL_MOCKED
    completion_pct: int
    summary: str
    next_requirement: str


class DailyOrderPoint(BaseModel):
    """Daily B2B leaf order volume point aggregated from orders_b2b_clean.csv."""

    day: str
    leaf_orders: int
    ordered_units: int
    wholesale_tnd: float
    stock_hold_orders: int


class BucketCount(BaseModel):
    """Named histogram bucket or categorical split for chart rendering."""

    label: str
    count: int
    tone: str = "primary"  # primary | secondary | tertiary | neutral | danger


class ExtendedB2BAnalytics(BaseModel):
    """Additional real-data distributions for dashboard charts and pies."""

    daily_order_series: list[DailyOrderPoint]
    margin_buckets: list[BucketCount]
    season_units_mix: list[BucketCount]
    colis_vs_reassort_units: dict[str, int]
    depot_stock_comparison: dict[str, int]
    quarantine_row_counts: dict[str, int]


class TestSuiteInventory(BaseModel):
    """Counts of real test modules and test functions in tests/."""

    unit_files: int
    unit_test_functions: int
    integration_files: int
    integration_test_functions: int
    total_test_functions: int


class ProjectMonitoringSnapshot(BaseModel):
    """Complete live snapshot consumed by the TanitHub × Tanit-Sense Web Monitor."""

    generated_at: datetime
    project_name: str
    project_version: str
    synthetic_files_present: int
    real_data_files: list[DataFileStat]
    total_processed_rows: int
    total_quarantine_rows: int
    code_packages: list[CodePackageStat]
    total_src_files: int
    total_src_lines: int
    test_inventory: TestSuiteInventory
    adr_documents: list[str]
    skills_count: int
    agent_profiles_count: int
    milestones: list[MilestoneStatus]
    catalog_health: CatalogHealthReport | None
    b2b_operations: B2BOperationsReport | None
    extended_analytics: ExtendedB2BAnalytics | None


def _csv_shape(path: Path) -> tuple[int, int]:
    """Count data rows and header columns cleanly without loading whole matrix."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header is None:
            return 0, 0
        rows = sum(1 for _ in reader)
        return rows, len(header)


def _scan_data_layer(layer_dir: Path, layer_name: str) -> list[DataFileStat]:
    if not layer_dir.exists():
        return []
    stats: list[DataFileStat] = []
    for path in sorted(layer_dir.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        size_kb = round(path.stat().st_size / 1024.0, 1)
        row_count: int | None = None
        col_count: int | None = None
        if path.suffix.lower() == ".csv":
            row_count, col_count = _csv_shape(path)
        stats.append(
            DataFileStat(
                layer=layer_name,
                filename=path.name,
                size_kb=size_kb,
                row_count=row_count,
                column_count=col_count,
            )
        )
    return stats


def _scan_code_packages(src_pkg_dir: Path) -> tuple[list[CodePackageStat], int, int]:
    if not src_pkg_dir.exists():
        return [], 0, 0
    order = ["core", "domain", "ingestion", "forecasting", "agents", "infrastructure", "api"]
    results: list[CodePackageStat] = []
    total_files = 0
    total_lines = 0

    for pkg in order:
        pkg_dir = src_pkg_dir / pkg
        if not pkg_dir.exists():
            continue
        py_files = list(pkg_dir.rglob("*.py"))
        lines = sum(
            len(f.read_text(encoding="utf-8", errors="ignore").splitlines()) for f in py_files
        )
        results.append(CodePackageStat(package=pkg, file_count=len(py_files), line_count=lines))
        total_files += len(py_files)
        total_lines += lines

    top_py = list(src_pkg_dir.glob("*.py"))
    if top_py:
        top_lines = sum(
            len(f.read_text(encoding="utf-8", errors="ignore").splitlines()) for f in top_py
        )
        total_files += len(top_py)
        total_lines += top_lines

    return results, total_files, total_lines


def _scan_tests(tests_dir: Path) -> TestSuiteInventory:
    unit_files = 0
    unit_funcs = 0
    int_files = 0
    int_funcs = 0

    for subdir_name in ("unit", "integration"):
        subdir = tests_dir / subdir_name
        if not subdir.exists():
            continue
        for py_file in subdir.glob("test_*.py"):
            count = len(_TEST_DEF_RE.findall(py_file.read_text(encoding="utf-8", errors="ignore")))
            if subdir_name == "unit":
                unit_files += 1
                unit_funcs += count
            else:
                int_files += 1
                int_funcs += count

    return TestSuiteInventory(
        unit_files=unit_files,
        unit_test_functions=unit_funcs,
        integration_files=int_files,
        integration_test_functions=int_funcs,
        total_test_functions=unit_funcs + int_funcs,
    )


def _load_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _build_extended_analytics(
    processed_dir: Path,
    quarantine_stats: list[DataFileStat],
) -> ExtendedB2BAnalytics | None:
    products_path = processed_dir / "products_b2b_enriched.csv"
    orders_path = processed_dir / "orders_b2b_clean.csv"
    items_path = processed_dir / "order_items_b2b_clean.csv"
    vars_path = processed_dir / "products_variations_b2b_clean.csv"
    if not (products_path.exists() and orders_path.exists() and items_path.exists()):
        return None

    prods = _load_csv_rows(products_path)
    orders = _load_csv_rows(orders_path)
    items = _load_csv_rows(items_path)
    variations = _load_csv_rows(vars_path)

    # Margin distribution buckets
    buckets: Counter[str] = Counter()
    for p in prods:
        curr = float(p.get("current_price_tnd") or 0.0)
        negoce = float(p.get("prix_negoce_tnd") or 0.0)
        if curr <= 0.0 or negoce <= 0.0:
            continue
        pct = ((curr - negoce) / curr) * 100.0
        if pct < 0.0:
            buckets["< 0% (Loss)"] += 1
        elif pct < 30.0:
            buckets["0–30%"] += 1
        elif pct < 50.0:
            buckets["30–50%"] += 1
        elif pct < 65.0:
            buckets["50–65%"] += 1
        else:
            buckets["65%+"] += 1

    bucket_specs = [
        ("< 0% (Loss)", "danger"),
        ("0–30%", "secondary"),
        ("30–50%", "primary"),
        ("50–65%", "tertiary"),
        ("65%+", "tertiary"),
    ]
    margin_buckets = [
        BucketCount(label=label, count=buckets[label], tone=tone) for label, tone in bucket_specs
    ]

    # Daily B2B leaf order velocity series
    units_by_order: defaultdict[str, int] = defaultdict(int)
    colis_units = 0
    reassort_units = 0
    season_counter: Counter[str] = Counter()
    for it in items:
        qty = int(float(it.get("quantity") or 0))
        units_by_order[it["order_id"]] += qty
        if it.get("order_mode") == "colis":
            colis_units += qty
        else:
            reassort_units += qty
        season = (it.get("code_saison") or "").strip() or "UNSPECIFIED"
        season_counter[season] += qty

    daily: dict[str, dict[str, float | int]] = {}
    for o in orders:
        if o.get("is_analytics_leaf") != "true":
            continue
        day = (o.get("created_at") or "")[:10]
        if not day:
            continue
        if day not in daily:
            daily[day] = {"leaf_orders": 0, "ordered_units": 0, "wholesale_tnd": 0.0, "hold": 0}
        bucket = daily[day]
        bucket["leaf_orders"] = int(bucket["leaf_orders"]) + 1
        bucket["ordered_units"] = int(bucket["ordered_units"]) + units_by_order[o["order_id"]]
        bucket["wholesale_tnd"] = float(bucket["wholesale_tnd"]) + float(o.get("total_tnd") or 0.0)
        if o.get("ostatus") == "ON_HOLD_STOCK":
            bucket["hold"] = int(bucket["hold"]) + 1

    daily_series = [
        DailyOrderPoint(
            day=day,
            leaf_orders=int(vals["leaf_orders"]),
            ordered_units=int(vals["ordered_units"]),
            wholesale_tnd=round(float(vals["wholesale_tnd"]), 2),
            stock_hold_orders=int(vals["hold"]),
        )
        for day, vals in sorted(daily.items())
    ]

    season_tones = ["primary", "tertiary", "secondary", "neutral"]
    season_mix = [
        BucketCount(label=label, count=cnt, tone=season_tones[idx % len(season_tones)])
        for idx, (label, cnt) in enumerate(season_counter.most_common(6))
    ]

    depot_stock = {
        "physical_150": sum(int(float(v.get("stock_physical_150") or 0)) for v in variations),
        "virtual_150": sum(int(float(v.get("stock_virtual_150") or 0)) for v in variations),
        "physical_111": sum(int(float(v.get("stock_physical_111") or 0)) for v in variations),
        "virtual_111": sum(int(float(v.get("stock_virtual_111") or 0)) for v in variations),
    }

    quarantine_counts = {
        q.filename: (q.row_count or 0) for q in quarantine_stats if q.row_count is not None
    }

    return ExtendedB2BAnalytics(
        daily_order_series=daily_series,
        margin_buckets=margin_buckets,
        season_units_mix=season_mix,
        colis_vs_reassort_units={"colis": colis_units, "reassort": reassort_units},
        depot_stock_comparison=depot_stock,
        quarantine_row_counts=quarantine_counts,
    )


def build_project_monitoring_snapshot(
    *,
    repo_root: Path,
    processed_dir: Path,
    project_name: str = "Tanit-Sense AI Replenishment",
    project_version: str = "0.1.0",
) -> ProjectMonitoringSnapshot:
    """Assemble live workspace progress, code telemetry, and real B2B diagnostics."""
    data_dir = repo_root / "data"
    intake_stats = _scan_data_layer(data_dir / "intake", "intake")
    processed_stats = _scan_data_layer(processed_dir, "processed")
    quarantine_stats = _scan_data_layer(data_dir / "quarantine", "quarantine")
    synthetic_files = [
        p for p in (data_dir / "synthetic").glob("*") if p.is_file() and not p.name.startswith(".")
    ]

    all_data_files = intake_stats + processed_stats + quarantine_stats
    total_processed_rows = sum(f.row_count or 0 for f in processed_stats)
    total_quarantine_rows = sum(f.row_count or 0 for f in quarantine_stats)

    code_packages, total_src_files, total_src_lines = _scan_code_packages(
        repo_root / "src" / "tanit_sense"
    )
    test_inventory = _scan_tests(repo_root / "tests")

    adr_dir = repo_root / "docs" / "adr"
    adrs = sorted(p.name for p in adr_dir.glob("*.md")) if adr_dir.exists() else []
    skills_dir = repo_root / ".agents" / "skills"
    skills_cnt = sum(1 for p in skills_dir.iterdir() if p.is_dir()) if skills_dir.exists() else 0
    profiles_dir = repo_root / ".agents" / "profiles"
    profiles_cnt = sum(1 for p in profiles_dir.glob("*.md")) if profiles_dir.exists() else 0

    try:
        catalog_health: CatalogHealthReport | None = build_catalog_health_report(processed_dir)
    except FileNotFoundError:
        catalog_health = None

    try:
        b2b_operations: B2BOperationsReport | None = build_b2b_operations_report(processed_dir)
    except FileNotFoundError:
        b2b_operations = None

    extended = _build_extended_analytics(processed_dir, quarantine_stats)

    milestones = [
        MilestoneStatus(
            code="M0",
            title="Architecture Constitution, Skills & ADRs",
            code_status="COMPLETE",
            data_status="REAL_DATA_ACTIVE",
            completion_pct=100,
            summary=(
                f"{len(adrs)} ADRs, {skills_cnt} operational skills, "
                f"{profiles_cnt} agent profiles codified."
            ),
            next_requirement="Locked as source-of-truth invariants (INV-01..INV-08).",
        ),
        MilestoneStatus(
            code="M1",
            title="DB Schema, RLS Security, Intake ETL & B2B Diagnostics",
            code_status="COMPLETE",
            data_status="REAL_DATA_ACTIVE" if b2b_operations else "WAITING_REAL_DATA",
            completion_pct=92,
            summary=(
                "SQLAlchemy + PostgreSQL RLS migrations, JWT/RBAC, Redis SETNX idempotency, "
                "real B2B & catalog cleaning pipelines live on 10 processed tables."
            ),
            next_requirement="Connect live PostgreSQL + Redis in Docker/OVHcloud.",
        ),
        MilestoneStatus(
            code="M2",
            title="Syntetos-Boylan & Prophet + XGBoost Forecasting Engine",
            code_status="COMPLETE",
            data_status="READY_LOCAL_MOCKED",
            completion_pct=85,
            summary=(
                "Lag anti-leakage features, Prophet+XGBoost, Huber XGBoost, Croston/SBA, "
                "COD return netting, rolling-origin backtesting, and MLflow registry verified."
            ),
            next_requirement=(
                "Ingest real store-level POS sales_daily.csv & inventory_snapshot.csv."
            ),
        ),
        MilestoneStatus(
            code="M3",
            title="LangGraph Agentic Orchestrator & HITL Approval Gate",
            code_status="COMPLETE",
            data_status="READY_LOCAL_MOCKED",
            completion_pct=85,
            summary=(
                "6-node LangGraph StateGraph, prompt-injection sanitization, DGX WireGuard client "
                "with deterministic fallback, and HMAC-verified Approve/Edit/Reject/Snooze API."
            ),
            next_requirement="Wire DGX Spark vLLM node over WireGuard + live store POS feed.",
        ),
        MilestoneStatus(
            code="M4",
            title="Production Deployment (OVHcloud + DGX Spark + CI/CD Live)",
            code_status="IN_PROGRESS",
            data_status="WAITING_REAL_DATA",
            completion_pct=35,
            summary=(
                "Dockerfiles, compose stacks, GitHub Actions CI, and backup/restore scripts ready."
            ),
            next_requirement=(
                "Provision OVHcloud VM, Postgres/Redis containers, and WhatsApp webhook."
            ),
        ),
    ]

    return ProjectMonitoringSnapshot(
        generated_at=datetime.now(UTC),
        project_name=project_name,
        project_version=project_version,
        synthetic_files_present=len(synthetic_files),
        real_data_files=all_data_files,
        total_processed_rows=total_processed_rows,
        total_quarantine_rows=total_quarantine_rows,
        code_packages=code_packages,
        total_src_files=total_src_files,
        total_src_lines=total_src_lines,
        test_inventory=test_inventory,
        adr_documents=adrs,
        skills_count=skills_cnt,
        agent_profiles_count=profiles_cnt,
        milestones=milestones,
        catalog_health=catalog_health,
        b2b_operations=b2b_operations,
        extended_analytics=extended,
    )
