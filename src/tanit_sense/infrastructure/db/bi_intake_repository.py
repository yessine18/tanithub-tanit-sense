"""Async PostgreSQL adapter for governed BI-result intake evidence."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from tanit_sense.agents.tools import BIForecastResult, ForecastGrain
from tanit_sense.domain.contracts import AwareDateTime
from tanit_sense.infrastructure.db.models import (
    BIForecastResultModel,
    BIIntakeBatchModel,
    BIIntakeQuarantineModel,
)
from tanit_sense.ingestion.contracts import BIForecastBatchOutcome

_DUPLICATE_WINDOW = timedelta(hours=24)


class PostgresBIIntakeRepository:
    """Persist one validated BI batch atomically inside an RLS-scoped transaction."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def was_processed_within(
        self,
        *,
        tenant_id: UUID,
        file_sha256: str,
        received_at: AwareDateTime,
    ) -> bool:
        """Return whether this tenant processed the same bytes in the previous 24 hours."""
        earliest = received_at - _DUPLICATE_WINDOW
        stmt = (
            select(BIIntakeBatchModel.id)
            .where(
                BIIntakeBatchModel.tenant_id == tenant_id,
                BIIntakeBatchModel.file_sha256 == file_sha256,
                BIIntakeBatchModel.received_at >= earliest,
                BIIntakeBatchModel.received_at <= received_at,
            )
            .limit(1)
        )
        return (await self._session.scalar(stmt)) is not None

    async def save_outcome(
        self,
        *,
        tenant_id: UUID,
        outcome: BIForecastBatchOutcome,
    ) -> None:
        """Store batch metadata, accepted records, and quarantine evidence without raw payloads."""
        if outcome.duplicate_batch:
            return
        if any(item.record.tenant_id != tenant_id for item in outcome.accepted):
            raise ValueError("BI intake outcome contains a cross-tenant accepted result")

        self._session.add(
            BIIntakeBatchModel(
                id=outcome.batch_id,
                tenant_id=tenant_id,
                received_at=outcome.received_at,
                file_sha256=outcome.file_sha256,
                reprocessed=outcome.reprocessed,
                accepted_count=len(outcome.accepted),
                quarantined_count=len(outcome.quarantined),
            )
        )
        for accepted in outcome.accepted:
            record = accepted.record
            self._session.add(
                BIForecastResultModel(
                    id=record.forecast_id,
                    tenant_id=tenant_id,
                    batch_id=outcome.batch_id,
                    store_id=record.store_id,
                    grain=record.grain.value,
                    sku_bcu=record.sku_bcu,
                    category_id=record.category_id,
                    horizon_days=record.horizon_days,
                    generated_at=record.generated_at,
                    data_cutoff=record.data_cutoff,
                    valid_until=record.valid_until,
                    source_system=record.source_system,
                    model_version=record.model_version,
                    p50_units=record.p50_units,
                    p90_units=record.p90_units,
                    confidence_score=record.confidence_score,
                    confidence_definition=record.confidence_definition,
                    calibration_method=record.calibration_method,
                    unit=record.unit,
                    cold_start=record.cold_start,
                    feature_families_json=sorted(record.feature_families),
                    quality_state=accepted.quality_state.value,
                    business_key=accepted.business_key,
                )
            )
        for quarantined in outcome.quarantined:
            self._session.add(
                BIIntakeQuarantineModel(
                    tenant_id=tenant_id,
                    batch_id=outcome.batch_id,
                    row_number=quarantined.row_number,
                    error_code=quarantined.error_code.value,
                    message=quarantined.message,
                    raw_fingerprint=quarantined.raw_fingerprint,
                )
            )
        await self._session.flush()

    async def latest_store_sku(
        self,
        *,
        tenant_id: UUID,
        store_id: UUID,
        sku_bcu: str,
    ) -> BIForecastResult | None:
        """Load the latest store-SKU BI result visible inside the active tenant context."""
        stmt = (
            select(BIForecastResultModel)
            .where(
                BIForecastResultModel.tenant_id == tenant_id,
                BIForecastResultModel.store_id == store_id,
                BIForecastResultModel.grain == ForecastGrain.STORE_SKU.value,
                BIForecastResultModel.sku_bcu == sku_bcu,
            )
            .order_by(desc(BIForecastResultModel.generated_at))
            .limit(1)
        )
        row = await self._session.scalar(stmt)
        if row is None:
            return None
        return BIForecastResult(
            forecast_id=row.id,
            tenant_id=row.tenant_id,
            store_id=row.store_id,
            grain=ForecastGrain(row.grain),
            sku_bcu=row.sku_bcu,
            category_id=row.category_id,
            horizon_days=row.horizon_days,
            generated_at=row.generated_at,
            data_cutoff=row.data_cutoff,
            valid_until=row.valid_until,
            source_system=row.source_system,
            model_version=row.model_version,
            p50_units=row.p50_units,
            p90_units=row.p90_units,
            confidence_score=row.confidence_score,
            confidence_definition=row.confidence_definition,
            calibration_method=row.calibration_method,
            unit=row.unit,
            cold_start=row.cold_start,
            feature_families=set(row.feature_families_json),
        )
