"""Authenticated and rate-limited workflow execution API tests."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from httpx import AsyncClient

from tanit_sense.api.dependencies import get_workflow_rate_limiter
from tanit_sense.api.main import app
from tanit_sense.api.v1.store_agent import get_store_agent_context
from tanit_sense.api.v1.workflow_execution import (
    get_workflow_execution_coordinator,
    get_workflow_input_provider,
    get_workflow_result_writer,
)
from tanit_sense.application.workflow_execution import UnavailableWorkflowInputProvider
from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, create_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.candidate_readiness import CandidateBlocker
from tanit_sense.domain.forecast_execution import (
    DeterministicForecastExecutionState,
    DeterministicForecastXAIResult,
)
from tanit_sense.domain.store_agent import build_store_agent_context
from tanit_sense.infrastructure.rate_limit import RateLimitDecision
from tanit_sense.ingestion.contracts import StoreLifecycleState, StoreProfileRecord


def _identity():
    tenant_id, user_id = uuid4(), uuid4()
    now = datetime.now(UTC)
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="API execution store",
        country_code="TN",
        region="Tunis",
        catchment_area="Urban",
        store_format="FASHION",
        lifecycle_state=StoreLifecycleState.ACTIVE,
        updated_at=now,
    )
    context = build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=tenant_id,
        actor_user_id=user_id,
        actor_role=PlatformRole.TENANT_VIEWER,
        subscription_tier=SubscriptionTier.PREMIUM,
        built_at=now,
    )
    token = create_access_token(
        user_id=user_id,
        tenant_id=tenant_id,
        role=PlatformRole.TENANT_VIEWER,
        subscription_tier=SubscriptionTier.PREMIUM,
        secret_key=settings.SECRET_KEY,
    )
    return context, token


def _result(context) -> DeterministicForecastXAIResult:
    return DeterministicForecastXAIResult(
        workflow_run_id=uuid4(),
        trace_id=uuid4(),
        tenant_id=context.tenant_id,
        store_id=context.store_id,
        executed_at=datetime.now(UTC),
        state=DeterministicForecastExecutionState.BLOCKED,
        blockers=[CandidateBlocker.NO_QUANTITATIVE_SOURCE],
        limitations=["No quantitative source"],
        quantitative_output_produced=False,
    )


class _AllowLimiter:
    async def check(self, *, tenant_id, user_id):
        assert tenant_id and user_id
        return RateLimitDecision(True, 10, 9, 0)


class _DenyLimiter:
    async def check(self, *, tenant_id, user_id):
        assert tenant_id and user_id
        return RateLimitDecision(False, 1, 0, 45)


class _Repository:
    async def save(self, *, tenant_id, result):
        assert tenant_id == result.tenant_id
        return result, True

    async def get(self, *, tenant_id, workflow_run_id):
        assert tenant_id and workflow_run_id
        return None


@pytest.mark.asyncio
async def test_execution_endpoint_accepts_only_scope_and_returns_no_store_result(
    async_client: AsyncClient,
) -> None:
    context, token = _identity()
    expected = _result(context)

    class _Coordinator:
        async def execute(self, *, context, scope, input_provider, result_repository):
            assert context.tenant_id == expected.tenant_id
            assert scope.target_id == "SKU-1"
            assert isinstance(input_provider, UnavailableWorkflowInputProvider)
            assert result_repository is not None
            return expected, True

    app.dependency_overrides[get_store_agent_context] = lambda: context
    app.dependency_overrides[get_workflow_rate_limiter] = lambda: _AllowLimiter()
    app.dependency_overrides[get_workflow_input_provider] = lambda: (
        UnavailableWorkflowInputProvider()
    )
    app.dependency_overrides[get_workflow_result_writer] = lambda: _Repository()
    app.dependency_overrides[get_workflow_execution_coordinator] = lambda: _Coordinator()
    try:
        response = await async_client.post(
            "/api/v1/workflow-executions",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "request_type": "FORECAST",
                "target_type": "SKU",
                "target_id": "SKU-1",
                "horizon_days": 14,
            },
        )
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        assert response.headers["x-ratelimit-remaining"] == "9"
        assert response.json()["workflow_run_id"] == str(expected.workflow_run_id)

        injected = await async_client.post(
            "/api/v1/workflow-executions",
            headers={"Authorization": f"Bearer {token}"},
            json={"request_type": "DASHBOARD", "tenant_id": str(uuid4())},
        )
        assert injected.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_rate_limit_blocks_before_execution(async_client: AsyncClient) -> None:
    context, token = _identity()

    class _Coordinator:
        async def execute(self, **kwargs):
            assert kwargs
            raise AssertionError("coordinator must not run after rate-limit rejection")

    app.dependency_overrides[get_store_agent_context] = lambda: context
    app.dependency_overrides[get_workflow_rate_limiter] = lambda: _DenyLimiter()
    app.dependency_overrides[get_workflow_input_provider] = lambda: (
        UnavailableWorkflowInputProvider()
    )
    app.dependency_overrides[get_workflow_result_writer] = lambda: _Repository()
    app.dependency_overrides[get_workflow_execution_coordinator] = lambda: _Coordinator()
    try:
        response = await async_client.post(
            "/api/v1/workflow-executions",
            headers={"Authorization": f"Bearer {token}"},
            json={"request_type": "DASHBOARD"},
        )
        assert response.status_code == 429
        assert response.headers["retry-after"] == "45"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_unconfigured_server_side_adapters_fail_closed(async_client: AsyncClient) -> None:
    context, token = _identity()
    app.dependency_overrides[get_store_agent_context] = lambda: context
    app.dependency_overrides[get_workflow_rate_limiter] = lambda: _AllowLimiter()
    app.dependency_overrides[get_workflow_input_provider] = lambda: (
        UnavailableWorkflowInputProvider()
    )
    app.dependency_overrides[get_workflow_result_writer] = lambda: _Repository()
    try:
        response = await async_client.post(
            "/api/v1/workflow-executions",
            headers={"Authorization": f"Bearer {token}"},
            json={"request_type": "DASHBOARD"},
        )
        assert response.status_code == 503
        assert "adapters are not configured" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_execution_endpoint_requires_authentication(async_client: AsyncClient) -> None:
    response = await async_client.post(
        "/api/v1/workflow-executions",
        json={"request_type": "DASHBOARD"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_local_poc_adapter_completes_cold_start_forecast_and_xai(
    async_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    context, token = _identity()
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "ENABLE_POC_WORKFLOW_INPUTS", True)
    monkeypatch.setattr(settings, "ENABLE_POC_PLATFORM_FORECAST", True)
    monkeypatch.setattr(settings, "ENABLE_POC_EXTERNAL_MARKET_EVIDENCE", True)
    get_workflow_input_provider.cache_clear()
    app.dependency_overrides[get_store_agent_context] = lambda: context
    app.dependency_overrides[get_workflow_rate_limiter] = lambda: _AllowLimiter()
    app.dependency_overrides[get_workflow_result_writer] = lambda: _Repository()
    try:
        response = await async_client.post(
            "/api/v1/workflow-executions",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "request_type": "FORECAST",
                "target_type": "SKU",
                "target_id": "POC-SKU-001",
                "horizon_days": 14,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["state"] == "COMPLETED"
        assert body["blockers"] == []
        assert body["forecast"]["state"] == "COLD_START"
        assert body["forecast"]["bi_baseline_p50_units"] is None
        assert body["forecast"]["final_p50_units"] == 36
        assert body["forecast"]["final_p90_units"] == 54
        assert body["forecast"]["horizon_days"] == 14
        assert body["xai"]["interval_low_units"] == 36
        assert body["xai"]["source_summary"] == (
            "Approved platform forecast; BI baseline unavailable"
        )
        market = body["xai"]["market_evidence"]
        assert len(market) == 2
        assert all(item["freshness_state"] == "ACTIVE" for item in market)
        web = next(item for item in market if item["feature_family"] == "web_trends")
        assert 0 < web["decay_factor"] < 1
        assert web["provenance_ref"].endswith(":external:web_trends")
        assert body["forecast"]["market_evidence"] == market
        assert body["quantitative_output_produced"] is True
        assert body["llm_used"] is False
        assert body["cart_prepared"] is True
        cart = body["cart_preparation"]
        assert cart["proposal"]["state"] == "DRAFT"
        assert cart["proposal"]["lines"][0]["proposed_quantity"] == 12
        assert cart["replenishment"]["total_landed_procurement_cost"] == 302.82
        assert cart["purchasing_authorized"] is False
        assert body["purchasing_authorized"] is False
        assert response.headers["x-workflow-result-created"] == "true"
    finally:
        get_workflow_input_provider.cache_clear()
        app.dependency_overrides.clear()
