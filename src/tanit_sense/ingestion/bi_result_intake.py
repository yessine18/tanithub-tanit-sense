"""Future BI-result intake and persistence ports with in-memory test adapters only."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import Protocol
from uuid import UUID

from pydantic import ValidationError

from tanit_sense.agents.tools import BIForecastResult, ForecastGrain
from tanit_sense.domain.contracts import AwareDateTime
from tanit_sense.ingestion.contracts import (
    AcceptedBIForecastRecord,
    BIForecastBatchOutcome,
    BIIntakeErrorCode,
    BIRecordQualityState,
    QuarantinedBIRecord,
)

_DUPLICATE_WINDOW = timedelta(hours=24)


class BatchWatermarkStore(Protocol):
    def was_processed_within(self, file_sha256: str, received_at: AwareDateTime) -> bool: ...

    def record_processed(self, file_sha256: str, received_at: AwareDateTime) -> None: ...


class BIForecastResultRepository(Protocol):
    def save_batch(
        self,
        tenant_id: UUID,
        records: list[AcceptedBIForecastRecord],
    ) -> None: ...

    def latest_store_sku(
        self,
        tenant_id: UUID,
        store_id: UUID,
        sku_bcu: str,
    ) -> BIForecastResult | None: ...


class InMemoryBatchWatermarkStore:
    """Test adapter; production persistence remains intentionally unimplemented."""

    def __init__(self) -> None:
        self._processed_at: dict[str, datetime] = {}

    def was_processed_within(self, file_sha256: str, received_at: AwareDateTime) -> bool:
        previous = self._processed_at.get(file_sha256)
        if previous is None:
            return False
        elapsed = received_at - previous
        return timedelta(0) <= elapsed <= _DUPLICATE_WINDOW

    def record_processed(self, file_sha256: str, received_at: AwareDateTime) -> None:
        self._processed_at[file_sha256] = received_at


class InMemoryBIForecastResultRepository:
    """Tenant-safe test repository; it is not a production database adapter."""

    def __init__(self) -> None:
        self._records: list[BIForecastResult] = []

    def save_batch(
        self,
        tenant_id: UUID,
        records: list[AcceptedBIForecastRecord],
    ) -> None:
        if any(item.record.tenant_id != tenant_id for item in records):
            raise ValueError("repository batch contains a cross-tenant BI result")
        self._records.extend(item.record for item in records)

    def latest_store_sku(
        self,
        tenant_id: UUID,
        store_id: UUID,
        sku_bcu: str,
    ) -> BIForecastResult | None:
        matches = [
            record
            for record in self._records
            if record.tenant_id == tenant_id
            and record.store_id == store_id
            and record.grain == ForecastGrain.STORE_SKU
            and record.sku_bcu == sku_bcu
        ]
        return max(matches, key=lambda record: record.generated_at, default=None)


def _fingerprint(raw: Mapping[str, object]) -> str:
    canonical = json.dumps(dict(raw), sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _business_key(record: BIForecastResult) -> str:
    entity = record.sku_bcu or record.category_id or "UNKNOWN"
    return "|".join(
        [
            str(record.tenant_id),
            str(record.store_id),
            record.grain.value,
            entity,
            str(record.horizon_days),
            record.generated_at.isoformat(),
            record.model_version,
        ]
    )


def process_bi_result_rows(
    rows: list[Mapping[str, object]],
    *,
    raw_batch_bytes: bytes,
    expected_tenant_id: UUID,
    received_at: AwareDateTime,
    current_date: date,
    watermark_store: BatchWatermarkStore,
    reprocess: bool = False,
) -> BIForecastBatchOutcome:
    """Validate BI rows independently and return accepted plus quarantined records."""

    file_sha256 = hashlib.sha256(raw_batch_bytes).hexdigest()
    if not reprocess and watermark_store.was_processed_within(file_sha256, received_at):
        return BIForecastBatchOutcome(
            received_at=received_at,
            file_sha256=file_sha256,
            duplicate_batch=True,
        )

    accepted: list[AcceptedBIForecastRecord] = []
    quarantined: list[QuarantinedBIRecord] = []
    seen_business_keys: set[str] = set()

    for row_number, raw in enumerate(rows, start=2):
        try:
            record = BIForecastResult.model_validate(raw)
        except ValidationError as exc:
            quarantined.append(
                QuarantinedBIRecord(
                    row_number=row_number,
                    error_code=BIIntakeErrorCode.INVALID_SCHEMA,
                    message=str(exc.errors()[0]["msg"]),
                    raw_fingerprint=_fingerprint(raw),
                )
            )
            continue

        if record.tenant_id != expected_tenant_id:
            quarantined.append(
                QuarantinedBIRecord(
                    row_number=row_number,
                    error_code=BIIntakeErrorCode.TENANT_MISMATCH,
                    message="BI result tenant does not match the intake tenant context",
                    raw_fingerprint=_fingerprint(raw),
                )
            )
            continue
        if record.data_cutoff > current_date:
            quarantined.append(
                QuarantinedBIRecord(
                    row_number=row_number,
                    error_code=BIIntakeErrorCode.FUTURE_DATA_CUTOFF,
                    message="BI result data cutoff is in the future",
                    raw_fingerprint=_fingerprint(raw),
                )
            )
            continue

        business_key = _business_key(record)
        if business_key in seen_business_keys:
            quarantined.append(
                QuarantinedBIRecord(
                    row_number=row_number,
                    error_code=BIIntakeErrorCode.DUPLICATE_RECORD,
                    message="Duplicate BI business key inside the same batch",
                    raw_fingerprint=_fingerprint(raw),
                )
            )
            continue

        seen_business_keys.add(business_key)
        quality_state = (
            BIRecordQualityState.STALE
            if current_date > record.valid_until
            else BIRecordQualityState.FRESH
        )
        accepted.append(
            AcceptedBIForecastRecord(
                record=record,
                quality_state=quality_state,
                business_key=business_key,
            )
        )

    watermark_store.record_processed(file_sha256, received_at)
    return BIForecastBatchOutcome(
        received_at=received_at,
        file_sha256=file_sha256,
        reprocessed=reprocess,
        accepted=accepted,
        quarantined=quarantined,
    )


def persist_accepted_bi_results(
    outcome: BIForecastBatchOutcome,
    *,
    tenant_id: UUID,
    repository: BIForecastResultRepository,
) -> None:
    """Persist accepted records through a tenant-explicit port; duplicate batches are no-ops."""

    if outcome.duplicate_batch:
        return
    repository.save_batch(tenant_id, outcome.accepted)
