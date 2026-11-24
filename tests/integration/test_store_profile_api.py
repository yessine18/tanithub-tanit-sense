"""Authenticated store-profile onboarding and role-boundary tests."""

from __future__ import annotations

from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from tanit_sense.api.main import app
from tanit_sense.api.v1.store_profile import get_store_profile_repository
from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, create_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.ingestion.contracts import StoreProfileRecord


class _ProfileRepository:
    def __init__(self) -> None:
        self.profile: StoreProfileRecord | None = None

    async def get(self, *, tenant_id: UUID) -> StoreProfileRecord | None:
        if self.profile is None or self.profile.tenant_id != tenant_id:
            return None
        return self.profile

    async def upsert(
        self,
        *,
        tenant_id: UUID,
        actor_user_id: UUID,
        actor_role: PlatformRole,
        profile: StoreProfileRecord,
    ) -> tuple[StoreProfileRecord, bool]:
        assert actor_user_id
        assert actor_role == PlatformRole.TENANT_ADMIN
        assert profile.tenant_id == tenant_id
        created = self.profile is None
        self.profile = profile
        return profile, created


def _token(
    tenant_id: UUID,
    role: PlatformRole,
    tier: SubscriptionTier = SubscriptionTier.PREMIUM,
) -> str:
    return create_access_token(
        user_id=uuid4(),
        tenant_id=tenant_id,
        role=role,
        subscription_tier=tier,
        secret_key=settings.SECRET_KEY,
    )


def _payload() -> dict[str, object]:
    return {
        "name": "Barsha Lac 2",
        "country_code": "TN",
        "region": "Tunis",
        "catchment_area": "Lac 2 and nearby offices",
        "store_format": "URBAN_FASHION",
        "primary_category": "WOMEN",
        "manager_preferences": {
            "risk_posture": "BALANCED",
            "primary_objective": "AVAILABILITY",
            "delivery_cadence": "WEEKLY",
            "alert_preference": "DAILY_SUMMARY",
            "local_context": "Office traffic is strongest on weekdays",
        },
        "operational_constraints": {
            "monthly_budget_cap_tnd": 12000,
            "storage_capacity_units": 900,
            "accepted_delivery_days": [1, 4],
            "logistics_mode": "HYBRID",
        },
    }


@pytest.mark.asyncio
async def test_admin_onboards_profile_and_viewer_reads_same_tenant(
    async_client: AsyncClient,
) -> None:
    tenant_id = uuid4()
    repository = _ProfileRepository()
    app.dependency_overrides[get_store_profile_repository] = lambda: repository
    try:
        admin_headers = {"Authorization": f"Bearer {_token(tenant_id, PlatformRole.TENANT_ADMIN)}"}
        response = await async_client.put(
            "/api/v1/store/profile", json=_payload(), headers=admin_headers
        )
        assert response.status_code == 200
        body = response.json()
        assert body["created"] is True
        assert body["profile"]["tenant_id"] == str(tenant_id)
        assert body["profile"]["store_id"] == str(tenant_id)
        assert body["profile"]["lifecycle_state"] == "COLD_START"
        assert body["profile"]["source_system"] == "TANITHUB_ONBOARDING_API"

        viewer_headers = {
            "Authorization": f"Bearer {_token(tenant_id, PlatformRole.TENANT_VIEWER)}"
        }
        read_response = await async_client.get("/api/v1/store/profile", headers=viewer_headers)
        assert read_response.status_code == 200
        assert read_response.json()["manager_preferences"]["primary_objective"] == ("AVAILABILITY")
    finally:
        app.dependency_overrides.pop(get_store_profile_repository, None)


@pytest.mark.asyncio
async def test_profile_api_rejects_client_identity_and_unauthorized_roles(
    async_client: AsyncClient,
) -> None:
    tenant_id = uuid4()
    repository = _ProfileRepository()
    app.dependency_overrides[get_store_profile_repository] = lambda: repository
    try:
        payload = _payload()
        payload["tenant_id"] = str(uuid4())
        admin_headers = {"Authorization": f"Bearer {_token(tenant_id, PlatformRole.TENANT_ADMIN)}"}
        assert (
            await async_client.put("/api/v1/store/profile", json=payload, headers=admin_headers)
        ).status_code == 422

        viewer_headers = {
            "Authorization": f"Bearer {_token(tenant_id, PlatformRole.TENANT_VIEWER)}"
        }
        assert (
            await async_client.put("/api/v1/store/profile", json=_payload(), headers=viewer_headers)
        ).status_code == 403

        platform_headers = {
            "Authorization": f"Bearer {_token(tenant_id, PlatformRole.PLATFORM_ADMIN)}"
        }
        assert (
            await async_client.get("/api/v1/store/profile", headers=platform_headers)
        ).status_code == 403

        starter_headers = {
            "Authorization": (
                f"Bearer {_token(tenant_id, PlatformRole.TENANT_ADMIN, SubscriptionTier.STARTER)}"
            )
        }
        assert (
            await async_client.get("/api/v1/store/profile", headers=starter_headers)
        ).status_code == 403
    finally:
        app.dependency_overrides.pop(get_store_profile_repository, None)
