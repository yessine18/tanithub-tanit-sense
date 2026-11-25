"""Immutable tenant-scoped persistence for deterministic workflow results."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from tanit_sense.core.security import hash_canonical_payload
from tanit_sense.domain.forecast_execution import DeterministicForecastXAIResult
from tanit_sense.infrastructure.db.models import WorkflowResultModel


class WorkflowResultIntegrityError(ValueError):
    """Raised on immutable conflicts or checksum failures."""


class PostgresWorkflowResultRepository:
    """Create-once result store; RLS supplies the database-level tenant boundary."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(
        self,
        *,
        tenant_id: UUID,
        workflow_run_id: UUID,
    ) -> DeterministicForecastXAIResult | None:
        row = await self._session.scalar(
            select(WorkflowResultModel).where(
                WorkflowResultModel.tenant_id == tenant_id,
                WorkflowResultModel.workflow_run_id == workflow_run_id,
            )
        )
        return None if row is None else self._to_contract(row)

    async def save(
        self,
        *,
        tenant_id: UUID,
        result: DeterministicForecastXAIResult,
    ) -> tuple[DeterministicForecastXAIResult, bool]:
        if result.tenant_id != tenant_id or result.store_id != tenant_id:
            raise ValueError("workflow result does not match the authenticated v1 tenant")

        payload = result.model_dump(mode="json")
        digest = hash_canonical_payload(payload)
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:workflow_run_id, 0))"),
            {"workflow_run_id": str(result.workflow_run_id)},
        )
        row = await self._session.scalar(
            select(WorkflowResultModel).where(
                WorkflowResultModel.tenant_id == tenant_id,
                WorkflowResultModel.workflow_run_id == result.workflow_run_id,
            )
        )
        if row is not None:
            existing = self._to_contract(row)
            if row.result_sha256 != digest:
                raise WorkflowResultIntegrityError(
                    "workflow run already exists with different immutable content"
                )
            return existing, False

        forecast = result.forecast
        row = WorkflowResultModel(
            workflow_run_id=result.workflow_run_id,
            tenant_id=tenant_id,
            store_id=result.store_id,
            trace_id=result.trace_id,
            execution_state=result.state.value,
            forecast_state=forecast.state.value if forecast is not None else None,
            sku_bcu=forecast.sku_bcu if forecast is not None else None,
            executed_at=result.executed_at,
            contract_version=result.contract_version,
            result_json=payload,
            result_sha256=digest,
        )
        self._session.add(row)
        await self._session.flush()
        return result, True

    @staticmethod
    def _to_contract(row: WorkflowResultModel) -> DeterministicForecastXAIResult:
        digest = hash_canonical_payload(row.result_json)
        if digest != row.result_sha256:
            raise WorkflowResultIntegrityError("workflow result checksum verification failed")
        result = DeterministicForecastXAIResult.model_validate(row.result_json)
        if (
            result.workflow_run_id,
            result.tenant_id,
            result.store_id,
            result.trace_id,
            result.state.value,
        ) != (
            row.workflow_run_id,
            row.tenant_id,
            row.store_id,
            row.trace_id,
            row.execution_state,
        ):
            raise WorkflowResultIntegrityError(
                "workflow result indexed fields do not match payload"
            )
        return result


__all__ = ["PostgresWorkflowResultRepository", "WorkflowResultIntegrityError"]
