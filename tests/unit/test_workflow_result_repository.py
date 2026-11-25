"""Immutable workflow-result repository tests."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from tanit_sense.core.security import hash_canonical_payload
from tanit_sense.domain.candidate_readiness import CandidateBlocker
from tanit_sense.domain.forecast_execution import (
    DeterministicForecastExecutionState,
    DeterministicForecastXAIResult,
)
from tanit_sense.infrastructure.db.models import WorkflowResultModel
from tanit_sense.infrastructure.db.workflow_result_repository import (
    PostgresWorkflowResultRepository,
    WorkflowResultIntegrityError,
)


class _Session:
    def __init__(self, result: WorkflowResultModel | None = None) -> None:
        self.result = result
        self.added: list[object] = []
        self.executed: list[tuple[object, object]] = []
        self.flush_count = 0

    async def execute(self, statement: object, params: object) -> None:
        self.executed.append((statement, params))

    async def scalar(self, statement: object) -> WorkflowResultModel | None:
        assert statement is not None
        return self.result

    def add(self, item: object) -> None:
        self.added.append(item)

    async def flush(self) -> None:
        self.flush_count += 1


def _result(tenant_id=None) -> DeterministicForecastXAIResult:
    tenant_id = tenant_id or uuid4()
    return DeterministicForecastXAIResult(
        workflow_run_id=uuid4(),
        trace_id=uuid4(),
        tenant_id=tenant_id,
        store_id=tenant_id,
        executed_at=datetime(2026, 11, 25, 12, tzinfo=UTC),
        state=DeterministicForecastExecutionState.BLOCKED,
        blockers=[CandidateBlocker.NO_QUANTITATIVE_SOURCE],
        limitations=["No governed quantitative source"],
        quantitative_output_produced=False,
    )


def _row(result: DeterministicForecastXAIResult) -> WorkflowResultModel:
    payload = result.model_dump(mode="json")
    return WorkflowResultModel(
        workflow_run_id=result.workflow_run_id,
        tenant_id=result.tenant_id,
        store_id=result.store_id,
        trace_id=result.trace_id,
        execution_state=result.state.value,
        forecast_state=None,
        sku_bcu=None,
        executed_at=result.executed_at,
        contract_version=result.contract_version,
        result_json=payload,
        result_sha256=hash_canonical_payload(payload),
    )


@pytest.mark.asyncio
async def test_repository_creates_result_once_with_checksum() -> None:
    result = _result()
    session = _Session()
    repository = PostgresWorkflowResultRepository(session)  # type: ignore[arg-type]

    stored, created = await repository.save(tenant_id=result.tenant_id, result=result)

    assert created is True
    assert stored == result
    row = next(item for item in session.added if isinstance(item, WorkflowResultModel))
    assert row.result_sha256 == hash_canonical_payload(row.result_json)
    assert session.flush_count == 1
    assert "pg_advisory_xact_lock" in str(session.executed[0][0])


@pytest.mark.asyncio
async def test_repository_returns_identical_retry_without_mutation() -> None:
    result = _result()
    session = _Session(_row(result))
    repository = PostgresWorkflowResultRepository(session)  # type: ignore[arg-type]

    stored, created = await repository.save(tenant_id=result.tenant_id, result=result)

    assert created is False
    assert stored == result
    assert session.added == []


@pytest.mark.asyncio
async def test_repository_rejects_immutable_conflict_and_checksum_tampering() -> None:
    result = _result()
    row = _row(result)
    repository = PostgresWorkflowResultRepository(_Session(row))  # type: ignore[arg-type]
    changed = result.model_copy(update={"limitations": ["Changed immutable content"]})
    with pytest.raises(WorkflowResultIntegrityError, match="different immutable content"):
        await repository.save(tenant_id=result.tenant_id, result=changed)

    row.result_json = {**row.result_json, "limitations": ["Tampered"]}
    with pytest.raises(WorkflowResultIntegrityError, match="checksum"):
        await repository.get(
            tenant_id=result.tenant_id,
            workflow_run_id=result.workflow_run_id,
        )


@pytest.mark.asyncio
async def test_repository_rejects_cross_tenant_result_before_query() -> None:
    result = _result()
    session = _Session()
    repository = PostgresWorkflowResultRepository(session)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="authenticated v1 tenant"):
        await repository.save(tenant_id=uuid4(), result=result)
    assert session.executed == []
