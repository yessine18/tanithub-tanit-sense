"""Development-only simulated authentication and profile API integration tests."""

from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import AsyncClient

from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, decode_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.simulation.demo_auth import demo_store_profile_repository


def _profile_payload() -> dict[str, object]:
    return {
        "name": "POC Lac 2",
        "country_code": "TN",
        "region": "Tunis",
        "catchment_area": "Lac 2 office area",
        "store_format": "shopping-center",
        "primary_category": "WOMEN",
        "manager_preferences": {
            "risk_posture": "balanced",
            "primary_objective": "availability",
            "delivery_cadence": "weekly",
            "alert_preference": "daily",
            "local_context": "Weekday office traffic",
        },
        "operational_constraints": {
            "monthly_budget_cap_tnd": None,
            "storage_capacity_units": None,
            "accepted_delivery_days": [],
            "logistics_mode": "not-decided",
        },
    }


@pytest.mark.asyncio
async def test_demo_session_and_profile_save_work_only_as_simulation(
    async_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "ENABLE_DEMO_AUTH", True)
    await demo_store_profile_repository.reset()
    try:
        response = await async_client.post(
            "/api/v1/demo/session",
            json={"manager_name": "Sarah", "store_reference": "poc-store:101:lac-2"},
        )
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        body = response.json()
        assert body["simulated_only"] is True
        assert body["expires_in_seconds"] <= 3600

        claims = decode_access_token(body["access_token"], settings.SECRET_KEY)
        assert claims.role == PlatformRole.TENANT_ADMIN
        assert claims.subscription_tier == SubscriptionTier.PREMIUM
        assert str(claims.tenant_id) == body["tenant_id"]

        profile_response = await async_client.put(
            "/api/v1/store/profile",
            json=_profile_payload(),
            headers={"Authorization": f"Bearer {body['access_token']}"},
        )
        assert profile_response.status_code == 200
        profile_body = profile_response.json()
        assert profile_body["created"] is True
        assert profile_body["profile"]["tenant_id"] == body["tenant_id"]
        assert profile_body["profile"]["lifecycle_state"] == "COLD_START"
    finally:
        await demo_store_profile_repository.reset()


@pytest.mark.asyncio
async def test_demo_session_rejects_privilege_fields_and_is_hidden_in_production(
    async_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "ENABLE_DEMO_AUTH", True)
    response = await async_client.post(
        "/api/v1/demo/session",
        json={
            "manager_name": "Sarah",
            "store_reference": "poc-store:101:lac-2",
            "tenant_id": str(uuid4()),
            "role": "PLATFORM_ADMIN",
        },
    )
    assert response.status_code == 422

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    hidden_response = await async_client.post(
        "/api/v1/demo/session",
        json={"manager_name": "Sarah", "store_reference": "poc-store:101:lac-2"},
    )
    assert hidden_response.status_code == 404

    openapi_response = await async_client.get("/api/v1/openapi.json")
    assert "/api/v1/demo/session" not in openapi_response.json()["paths"]
