"""Normalize approved TanitHub database exports without direct ERP/POS coupling.

This utility is deliberately schema-driven: callers provide the fields that are approved as
platform signals or constraints. Fields identifying direct ERP/POS integration are rejected,
not silently propagated into Tanit-Sense.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

FORBIDDEN_DIRECT_SOURCE_TOKENS = ("erp", "pos", "till_receipt", "cash_register")


def is_forbidden_direct_source_field(field_name: str) -> bool:
    normalized = field_name.strip().lower()
    return any(token in normalized for token in FORBIDDEN_DIRECT_SOURCE_TOKENS)


def validate_approved_fields(approved_fields: Iterable[str]) -> tuple[str, ...]:
    fields = tuple(dict.fromkeys(field.strip() for field in approved_fields if field.strip()))
    forbidden = sorted(field for field in fields if is_forbidden_direct_source_field(field))
    if forbidden:
        raise ValueError(f"Direct ERP/POS fields are outside the Tanit-Sense contract: {forbidden}")
    if not fields:
        raise ValueError("At least one approved platform field is required")
    return fields


def normalize_platform_export(
    source_csv: Path,
    destination_csv: Path,
    *,
    approved_fields: Iterable[str],
) -> int:
    """Copy only explicitly approved platform fields into a normalized UTF-8 CSV."""
    fields = validate_approved_fields(approved_fields)
    with source_csv.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        missing = sorted(set(fields) - set(reader.fieldnames or []))
        if missing:
            raise ValueError(f"Approved fields missing from source export: {missing}")
        rows = [{field: (row.get(field) or "").strip() for field in fields} for row in reader]

    destination_csv.parent.mkdir(parents=True, exist_ok=True)
    with destination_csv.open("w", encoding="utf-8", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    raise SystemExit(
        "No default transformation is assumed. Import normalize_platform_export and provide "
        "an owner-approved field allowlist for the selected intake export."
    )
