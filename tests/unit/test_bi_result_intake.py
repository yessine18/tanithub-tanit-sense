from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from tanit_sense.infrastructure.db import (
    BIForecastResultModel,
    BIIntakeBatchModel,
    BIIntakeQuarantineModel,
    PostgresBIIntakeRepository,
)
from tanit_sense.ingestion.bi_result_intake import (
    InMemoryBatchWatermarkStore,
    InMemoryBIForecastResultRepository,
    persist_accepted_bi_results,
    process_bi_result_rows,
)
from tanit_sense.ingestion.contracts import BIIntakeErrorCode, BIRecordQualityState

RECEIVED_AT = datetime(2026, 11, 23, 12, tzinfo=UTC)
CURRENT_DATE = date(2026, 11, 23)


def _row(tenant_id: UUID, store_id: UUID, *, sku: str = "SKU-1") -> dict[str, object]:
    return {
        "tenant_id": str(tenant_id),
        "store_id": str(store_id),
        "sku_bcu": sku,
        "horizon_days": 7,
        "generated_at": "2026-11-22T10:00:00Z",
        "data_cutoff": "2026-11-21",
        "valid_until": "2026-11-30",
        "model_version": "bi-contract-sim-v1",
        "p50_units": 30,
        "p90_units": 45,
        "confidence_score": 0.8,
        "confidence_definition": "Synthetic contract confidence",
        "feature_families": ["sales_history", "seasonality"],
    }


def _bytes(rows: list[dict[str, object]]) -> bytes:
    return json.dumps(rows, sort_keys=True).encode("utf-8")


def test_bad_record_is_quarantined_without_blocking_valid_store() -> None:
    tenant_id = uuid4()
    valid = _row(tenant_id, uuid4())
    invalid = _row(tenant_id, uuid4(), sku="SKU-BAD")
    invalid["p90_units"] = 10
    rows = [valid, invalid]

    outcome = process_bi_result_rows(
        rows,
        raw_batch_bytes=_bytes(rows),
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT,
        current_date=CURRENT_DATE,
        watermark_store=InMemoryBatchWatermarkStore(),
    )

    assert len(outcome.accepted) == 1
    assert outcome.accepted[0].record.sku_bcu == "SKU-1"
    assert len(outcome.quarantined) == 1
    assert outcome.quarantined[0].row_number == 3
    assert outcome.quarantined[0].error_code == BIIntakeErrorCode.INVALID_SCHEMA


def test_tenant_mismatch_and_future_cutoff_have_stable_error_codes() -> None:
    tenant_id = uuid4()
    wrong_tenant = _row(uuid4(), uuid4())
    future = _row(tenant_id, uuid4(), sku="SKU-FUTURE")
    future.update(
        {
            "generated_at": "2026-11-25T10:00:00Z",
            "data_cutoff": "2026-11-24",
            "valid_until": "2026-11-30",
        }
    )
    rows = [wrong_tenant, future]

    outcome = process_bi_result_rows(
        rows,
        raw_batch_bytes=_bytes(rows),
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT,
        current_date=CURRENT_DATE,
        watermark_store=InMemoryBatchWatermarkStore(),
    )

    assert [item.error_code for item in outcome.quarantined] == [
        BIIntakeErrorCode.TENANT_MISMATCH,
        BIIntakeErrorCode.FUTURE_DATA_CUTOFF,
    ]


def test_stale_result_is_preserved_with_visible_quality_state() -> None:
    tenant_id = uuid4()
    stale = _row(tenant_id, uuid4())
    stale["valid_until"] = "2026-11-22"

    outcome = process_bi_result_rows(
        [stale],
        raw_batch_bytes=_bytes([stale]),
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT,
        current_date=CURRENT_DATE,
        watermark_store=InMemoryBatchWatermarkStore(),
    )

    assert outcome.quarantined == []
    assert outcome.accepted[0].quality_state == BIRecordQualityState.STALE


def test_duplicate_business_key_is_quarantined_inside_batch() -> None:
    tenant_id = uuid4()
    row = _row(tenant_id, uuid4())
    rows = [row, dict(row)]

    outcome = process_bi_result_rows(
        rows,
        raw_batch_bytes=_bytes(rows),
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT,
        current_date=CURRENT_DATE,
        watermark_store=InMemoryBatchWatermarkStore(),
    )

    assert len(outcome.accepted) == 1
    assert outcome.quarantined[0].error_code == BIIntakeErrorCode.DUPLICATE_RECORD


def test_duplicate_batch_is_skipped_for_24_hours_unless_reprocessed() -> None:
    tenant_id = uuid4()
    rows = [_row(tenant_id, uuid4())]
    raw = _bytes(rows)
    watermarks = InMemoryBatchWatermarkStore()

    first = process_bi_result_rows(
        rows,
        raw_batch_bytes=raw,
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT,
        current_date=CURRENT_DATE,
        watermark_store=watermarks,
    )
    duplicate = process_bi_result_rows(
        rows,
        raw_batch_bytes=raw,
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT + timedelta(hours=1),
        current_date=CURRENT_DATE,
        watermark_store=watermarks,
    )
    replay = process_bi_result_rows(
        rows,
        raw_batch_bytes=raw,
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT + timedelta(hours=2),
        current_date=CURRENT_DATE,
        watermark_store=watermarks,
        reprocess=True,
    )

    assert first.duplicate_batch is False
    assert duplicate.duplicate_batch is True
    assert duplicate.accepted == []
    assert replay.reprocessed is True
    assert len(replay.accepted) == 1


def test_repository_port_keeps_tenants_isolated_and_returns_latest() -> None:
    tenant_id, other_tenant = uuid4(), uuid4()
    store_id = uuid4()
    rows = [_row(tenant_id, store_id)]
    outcome = process_bi_result_rows(
        rows,
        raw_batch_bytes=_bytes(rows),
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT,
        current_date=CURRENT_DATE,
        watermark_store=InMemoryBatchWatermarkStore(),
    )
    repository = InMemoryBIForecastResultRepository()
    persist_accepted_bi_results(outcome, tenant_id=tenant_id, repository=repository)

    assert repository.latest_store_sku(tenant_id, store_id, "SKU-1") is not None
    assert repository.latest_store_sku(other_tenant, store_id, "SKU-1") is None

    with pytest.raises(ValueError, match="cross-tenant"):
        repository.save_batch(other_tenant, outcome.accepted)


@pytest.mark.asyncio
async def test_postgres_repository_stages_batch_results_and_quarantine_atomically() -> None:
    class _Session:
        def __init__(self) -> None:
            self.added: list[object] = []
            self.flushed = False

        def add(self, item: object) -> None:
            self.added.append(item)

        async def flush(self) -> None:
            self.flushed = True

    tenant_id = uuid4()
    valid = _row(tenant_id, uuid4())
    invalid = _row(tenant_id, uuid4(), sku="SKU-BAD")
    invalid["p90_units"] = 1
    rows = [valid, invalid]
    outcome = process_bi_result_rows(
        rows,
        raw_batch_bytes=_bytes(rows),
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT,
        current_date=CURRENT_DATE,
        watermark_store=InMemoryBatchWatermarkStore(),
    )
    session = _Session()
    repository = PostgresBIIntakeRepository(session)  # type: ignore[arg-type]

    await repository.save_outcome(tenant_id=tenant_id, outcome=outcome)

    assert session.flushed is True
    assert sum(isinstance(item, BIIntakeBatchModel) for item in session.added) == 1
    assert sum(isinstance(item, BIForecastResultModel) for item in session.added) == 1
    assert sum(isinstance(item, BIIntakeQuarantineModel) for item in session.added) == 1
    stored_result = next(item for item in session.added if isinstance(item, BIForecastResultModel))
    assert stored_result.tenant_id == tenant_id
    assert stored_result.batch_id == outcome.batch_id
    assert stored_result.quality_state == BIRecordQualityState.FRESH.value


@pytest.mark.asyncio
async def test_postgres_repository_rejects_cross_tenant_outcome() -> None:
    class _Session:
        def add(self, item: object) -> None:
            raise AssertionError(f"unexpected write: {item}")

        async def flush(self) -> None:
            raise AssertionError("unexpected flush")

    tenant_id = uuid4()
    rows = [_row(tenant_id, uuid4())]
    outcome = process_bi_result_rows(
        rows,
        raw_batch_bytes=_bytes(rows),
        expected_tenant_id=tenant_id,
        received_at=RECEIVED_AT,
        current_date=CURRENT_DATE,
        watermark_store=InMemoryBatchWatermarkStore(),
    )
    repository = PostgresBIIntakeRepository(_Session())  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="cross-tenant"):
        await repository.save_outcome(tenant_id=uuid4(), outcome=outcome)
