"""Authenticated store-agent context API tests."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from tanit_sense.api.main import app
from tanit_sense.api.v1.store_profile import get_store_profile_repository
from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, create_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.ingestion.contracts import StoreLifecycleState, StoreProfileRecord


class _Repository:
    def __init__(self, profile: StoreProfileRecord | None) -> None:
        self.profile = profile

    async def get(self, *, tenant_id: UUID) -> StoreProfileRecord | None:
        assert isinstance(tenant_id, UUID)
        return self.profile


def _token(tenant_id: UUID, tier: SubscriptionTier = SubscriptionTier.PREMIUM) -> str:
    return create_access_token(
        user_id=uuid4(),
        tenant_id=tenant_id,
        role=PlatformRole.TENANT_VIEWER,
        subscription_tier=tier,
        secret_key=settings.SECRET_KEY,
    )


def _profile(tenant_id: UUID) -> StoreProfileRecord:
    return StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Barsha Lac 2",
        country_code="TN",
        region="Tunis",
        catchment_area="Lac 2",
        store_format="URBAN_FASHION",
        lifecycle_state=StoreLifecycleState.COLD_START,
        source_system="TANITHUB_ONBOARDING_API",
        updated_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_context_endpoint_uses_verified_tenant_and_profile(async_client: AsyncClient) -> None:
    tenant_id = uuid4()
    app.dependency_overrides[get_store_profile_repository] = lambda: _Repository(
        _profile(tenant_id)
    )
    try:
        response = await async_client.get(
            "/api/v1/store-agent/context",
            headers={"Authorization": f"Bearer {_token(tenant_id)}"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["tenant_id"] == str(tenant_id)
        assert body["store_id"] == str(tenant_id)
        assert body["routing_state"] == "COLD_START_PROFILE"
        assert body["preferences_are_demand_evidence"] is False
        assert body["cross_store_context_policy"] == "DISABLED_PENDING_APPROVAL"
    finally:
        app.dependency_overrides.pop(get_store_profile_repository, None)


@pytest.mark.asyncio
async def test_context_endpoint_fails_closed_for_missing_or_foreign_profile(
    async_client: AsyncClient,
) -> None:
    tenant_id = uuid4()
    headers = {"Authorization": f"Bearer {_token(tenant_id)}"}
    try:
        app.dependency_overrides[get_store_profile_repository] = lambda: _Repository(None)
        missing = await async_client.get("/api/v1/store-agent/context", headers=headers)
        assert missing.status_code == 404

        app.dependency_overrides[get_store_profile_repository] = lambda: _Repository(
            _profile(uuid4())
        )
        foreign = await async_client.get("/api/v1/store-agent/context", headers=headers)
        assert foreign.status_code == 403
    finally:
        app.dependency_overrides.pop(get_store_profile_repository, None)


@pytest.mark.asyncio
async def test_context_endpoint_rejects_starter_subscription(async_client: AsyncClient) -> None:
    tenant_id = uuid4()
    app.dependency_overrides[get_store_profile_repository] = lambda: _Repository(
        _profile(tenant_id)
    )
    try:
        response = await async_client.get(
            "/api/v1/store-agent/context",
            headers={"Authorization": f"Bearer {_token(tenant_id, SubscriptionTier.STARTER)}"},
        )
        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(get_store_profile_repository, None)
