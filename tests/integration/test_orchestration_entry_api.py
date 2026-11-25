"""Authenticated orchestration-entry API tests."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from httpx import AsyncClient

from tanit_sense.api.main import app
from tanit_sense.api.v1.store_agent import get_store_agent_context
from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.store_agent import build_store_agent_context
from tanit_sense.ingestion.contracts import StoreLifecycleState, StoreProfileRecord


def _context(lifecycle: StoreLifecycleState = StoreLifecycleState.COLD_START):
    tenant_id = uuid4()
    now = datetime.now(UTC)
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="API test store",
        country_code="TN",
        region="Tunis",
        catchment_area="Urban",
        store_format="FASHION",
        lifecycle_state=lifecycle,
        updated_at=now,
    )
    return build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_ADMIN,
        subscription_tier=SubscriptionTier.PREMIUM,
        built_at=now,
    )


@pytest.mark.asyncio
async def test_workflow_entry_returns_traceable_non_executing_decision(
    async_client: AsyncClient,
) -> None:
    context = _context()
    app.dependency_overrides[get_store_agent_context] = lambda: context
    try:
        response = await async_client.post(
            "/api/v1/store-agent/workflow-entry",
            json={
                "request_type": "FORECAST",
                "target_type": "SKU",
                "target_id": "SKU-100",
                "horizon_days": 14,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["tenant_id"] == str(context.tenant_id)
        assert body["store_id"] == str(context.store_id)
        assert body["entry_status"] == "COLD_START_EVIDENCE_REQUIRED"
        assert body["next_node"] == "COLD_START_EVIDENCE_ROUTING"
        assert body["execution_started"] is False
        assert body["llm_invoked"] is False
        assert body["purchasing_authorized"] is False
        assert body["workflow_run_id"] != body["trace_id"]
    finally:
        app.dependency_overrides.pop(get_store_agent_context, None)


@pytest.mark.asyncio
async def test_workflow_entry_rejects_client_identity_and_invalid_scope(
    async_client: AsyncClient,
) -> None:
    context = _context(StoreLifecycleState.ACTIVE)
    app.dependency_overrides[get_store_agent_context] = lambda: context
    try:
        injected = await async_client.post(
            "/api/v1/store-agent/workflow-entry",
            json={
                "request_type": "DASHBOARD",
                "tenant_id": str(uuid4()),
                "role": "PLATFORM_ADMIN",
            },
        )
        assert injected.status_code == 422

        invalid_target = await async_client.post(
            "/api/v1/store-agent/workflow-entry",
            json={"request_type": "FORECAST", "target_type": "SKU"},
        )
        assert invalid_target.status_code == 422
    finally:
        app.dependency_overrides.pop(get_store_agent_context, None)
