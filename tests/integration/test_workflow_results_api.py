"""Authenticated workflow-result retrieval tests."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from tanit_sense.api.main import app
from tanit_sense.api.v1.workflow_results import get_workflow_result_repository
from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, create_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.candidate_readiness import CandidateBlocker
from tanit_sense.domain.forecast_execution import (
    DeterministicForecastExecutionState,
    DeterministicForecastXAIResult,
)


class _Repository:
    def __init__(self, result: DeterministicForecastXAIResult) -> None:
        self.result = result

    async def get(
        self,
        *,
        tenant_id: UUID,
        workflow_run_id: UUID,
    ) -> DeterministicForecastXAIResult | None:
        if tenant_id != self.result.tenant_id or workflow_run_id != self.result.workflow_run_id:
            return None
        return self.result


def _result() -> DeterministicForecastXAIResult:
    tenant_id = uuid4()
    return DeterministicForecastXAIResult(
        workflow_run_id=uuid4(),
        trace_id=uuid4(),
        tenant_id=tenant_id,
        store_id=tenant_id,
        executed_at=datetime.now(UTC),
        state=DeterministicForecastExecutionState.BLOCKED,
        blockers=[CandidateBlocker.NO_QUANTITATIVE_SOURCE],
        limitations=["No governed quantitative source"],
        quantitative_output_produced=False,
    )


def _token(tenant_id: UUID, tier: SubscriptionTier = SubscriptionTier.PREMIUM) -> str:
    return create_access_token(
        user_id=uuid4(),
        tenant_id=tenant_id,
        role=PlatformRole.TENANT_VIEWER,
        subscription_tier=tier,
        secret_key=settings.SECRET_KEY,
    )


@pytest.mark.asyncio
async def test_tenant_reader_retrieves_immutable_result_without_caching(
    async_client: AsyncClient,
) -> None:
    result = _result()
    app.dependency_overrides[get_workflow_result_repository] = lambda: _Repository(result)
    try:
        response = await async_client.get(
            f"/api/v1/workflow-results/{result.workflow_run_id}",
            headers={"Authorization": f"Bearer {_token(result.tenant_id)}"},
        )
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        assert response.json()["workflow_run_id"] == str(result.workflow_run_id)
        assert response.json()["purchasing_authorized"] is False
    finally:
        app.dependency_overrides.pop(get_workflow_result_repository, None)


@pytest.mark.asyncio
async def test_foreign_tenant_and_starter_cannot_retrieve_result(
    async_client: AsyncClient,
) -> None:
    result = _result()
    app.dependency_overrides[get_workflow_result_repository] = lambda: _Repository(result)
    try:
        foreign = await async_client.get(
            f"/api/v1/workflow-results/{result.workflow_run_id}",
            headers={"Authorization": f"Bearer {_token(uuid4())}"},
        )
        assert foreign.status_code == 404

        starter = await async_client.get(
            f"/api/v1/workflow-results/{result.workflow_run_id}",
            headers={
                "Authorization": (f"Bearer {_token(result.tenant_id, SubscriptionTier.STARTER)}")
            },
        )
        assert starter.status_code == 403
    finally:
        app.dependency_overrides.pop(get_workflow_result_repository, None)
