from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest

from tanit_sense.core.exceptions import DataQualityException
from tanit_sense.ingestion.b2b_bridge import (
    load_bi_forecast_batch,
    load_external_evidence_gracefully,
)


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_bi_batch_validates_declared_provenance(tmp_path: Path) -> None:
    tenant_id, store_id = uuid4(), uuid4()
    path = tmp_path / "bi.csv"
    _write_csv(
        path,
        [
            {
                "tenant_id": str(tenant_id),
                "store_id": str(store_id),
                "sku_bcu": "SKU-1",
                "horizon_days": "7",
                "generated_at": "2026-11-18T10:00:00Z",
                "data_cutoff": "2026-11-17",
                "valid_until": "2026-11-21",
                "model_version": "bi-1",
                "p50_units": "30",
                "p90_units": "45",
                "confidence_score": "0.8",
                "confidence_definition": "BI offline calibration score",
                "unit": "units",
                "cold_start": "false",
                "feature_families": "sales_history,seasonality",
            }
        ],
    )
    batch = load_bi_forecast_batch(path, current_date=date(2026, 11, 19))
    assert batch.records[0].model_version == "bi-1"
    with pytest.raises(DataQualityException):
        load_bi_forecast_batch(path, current_date=date(2026, 11, 25))


def test_missing_external_evidence_is_neutralized(tmp_path: Path) -> None:
    batch = load_external_evidence_gracefully(tmp_path / "missing.csv")
    assert batch.records == []
