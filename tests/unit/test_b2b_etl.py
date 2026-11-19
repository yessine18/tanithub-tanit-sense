from __future__ import annotations

import csv
from pathlib import Path

import pytest

from scripts.clean_and_link_b2b_data import (
    normalize_platform_export,
    validate_approved_fields,
)


def test_direct_system_fields_are_rejected() -> None:
    with pytest.raises(ValueError, match="outside the Tanit-Sense contract"):
        validate_approved_fields(["store_id", "erp_sync_status"])


def test_allowlisted_platform_export(tmp_path: Path) -> None:
    source = tmp_path / "source.csv"
    destination = tmp_path / "normalized.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["store_id", "catchment", "unused"])
        writer.writeheader()
        writer.writerow({"store_id": "S1", "catchment": "Tunis", "unused": "drop"})
    count = normalize_platform_export(
        source,
        destination,
        approved_fields=["store_id", "catchment"],
    )
    assert count == 1
    assert destination.read_text(encoding="utf-8").splitlines() == [
        "store_id,catchment",
        "S1,Tunis",
    ]
