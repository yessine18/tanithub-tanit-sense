"""Typed adapters for approved TanitHub intake exports and BI result batches."""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import BaseModel

from tanit_sense.core.exceptions import DataQualityException
from tanit_sense.ingestion.contracts import (
    BIForecastResult,
    ExternalMarketEvidenceRecord,
    PlatformSignalRecord,
    SupplierCatalogRecord,
)
from tanit_sense.ingestion.validator import IngestionValidator

logger = logging.getLogger(__name__)
ModelT = TypeVar("ModelT", bound=BaseModel)


@dataclass(frozen=True)
class ValidatedBatch(Generic[ModelT]):
    file_hash: str
    records: list[ModelT]
    skipped_duplicate: bool = False


def _load_batch(
    csv_path: Path,
    model_cls: type[ModelT],
    *,
    processed_hashes: set[str] | None = None,
) -> ValidatedBatch[ModelT]:
    raw_bytes = csv_path.read_bytes()
    file_hash = IngestionValidator.compute_file_hash(raw_bytes)
    if processed_hashes and IngestionValidator.check_duplicate_batch(file_hash, processed_hashes):
        return ValidatedBatch(file_hash=file_hash, records=[], skipped_duplicate=True)
    rows = csv.DictReader(raw_bytes.decode("utf-8-sig").splitlines())
    return ValidatedBatch(
        file_hash=file_hash,
        records=[model_cls.model_validate(row) for row in rows],
    )


def load_bi_forecast_batch(
    csv_path: Path,
    *,
    current_date: date,
    processed_hashes: set[str] | None = None,
) -> ValidatedBatch[BIForecastResult]:
    batch = _load_batch(csv_path, BIForecastResult, processed_hashes=processed_hashes)
    for result in batch.records:
        IngestionValidator.verify_provenance_window(
            data_cutoff=result.data_cutoff,
            valid_until=result.valid_until,
            current_date=current_date,
            source_name=f"BI result {result.model_version}",
        )
    return batch


def load_platform_signal_batch(
    csv_path: Path, *, processed_hashes: set[str] | None = None
) -> ValidatedBatch[PlatformSignalRecord]:
    return _load_batch(csv_path, PlatformSignalRecord, processed_hashes=processed_hashes)


def load_external_evidence_gracefully(
    csv_path: Path, *, processed_hashes: set[str] | None = None
) -> ValidatedBatch[ExternalMarketEvidenceRecord]:
    """Neutralize optional external evidence when absent or invalid."""
    if not csv_path.exists():
        logger.warning("Optional external evidence missing at %s; neutralizing.", csv_path)
        return ValidatedBatch(file_hash="", records=[])
    try:
        return _load_batch(
            csv_path,
            ExternalMarketEvidenceRecord,
            processed_hashes=processed_hashes,
        )
    except (DataQualityException, ValueError, OSError) as exc:
        logger.warning("Optional external evidence neutralized: %s", exc)
        return ValidatedBatch(file_hash="", records=[])


def load_supplier_catalog_batch(
    csv_path: Path, *, processed_hashes: set[str] | None = None
) -> ValidatedBatch[SupplierCatalogRecord]:
    return _load_batch(csv_path, SupplierCatalogRecord, processed_hashes=processed_hashes)
