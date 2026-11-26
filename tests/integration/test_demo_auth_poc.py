"""Development-only simulated authentication and profile API integration tests."""

from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import AsyncClient

from tanit_sense.api.dependencies import get_workflow_rate_limiter
from tanit_sense.api.v1.workflow_execution import get_workflow_input_provider
from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, decode_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.simulation.demo_auth import (
    demo_store_profile_repository,
    demo_workflow_result_repository,
)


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


@pytest.mark.asyncio
async def test_local_demo_runs_and_reads_tenant_scoped_immutable_workflow(
    async_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "ENABLE_DEMO_AUTH", True)
    monkeypatch.setattr(settings, "ENABLE_POC_WORKFLOW_INPUTS", True)
    monkeypatch.setattr(settings, "ENABLE_POC_PLATFORM_FORECAST", True)
    monkeypatch.setattr(settings, "ENABLE_POC_EXTERNAL_MARKET_EVIDENCE", True)
    get_workflow_input_provider.cache_clear()
    get_workflow_rate_limiter.cache_clear()
    await demo_store_profile_repository.reset()
    await demo_workflow_result_repository.reset()
    try:
        session = await async_client.post(
            "/api/v1/demo/session",
            json={"manager_name": "Sarah", "store_reference": "poc-store:101:lac-2"},
        )
        token = session.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        profile = await async_client.put(
            "/api/v1/store/profile", json=_profile_payload(), headers=headers
        )
        assert profile.status_code == 200

        execution = await async_client.post(
            "/api/v1/workflow-executions",
            headers=headers,
            json={
                "request_type": "FORECAST",
                "target_type": "SKU",
                "target_id": "POC-SKU-001",
                "horizon_days": 14,
            },
        )
        assert execution.status_code == 200
        result = execution.json()
        assert result["state"] == "COMPLETED"
        assert result["forecast"]["state"] == "COLD_START"
        assert result["forecast"]["final_p50_units"] == 36
        assert result["forecast"]["final_p90_units"] == 54
        assert len(result["xai"]["market_evidence"]) == 2
        assert result["cart_prepared"] is True
        assert result["cart_preparation"]["proposal"]["state"] == "DRAFT"
        assert result["cart_preparation"]["proposal"]["lines"][0]["proposed_quantity"] == 12
        assert result["purchasing_authorized"] is False

        saved = await async_client.get(
            f"/api/v1/workflow-results/{result['workflow_run_id']}", headers=headers
        )
        assert saved.status_code == 200
        assert saved.json() == result

        other_session = await async_client.post(
            "/api/v1/demo/session",
            json={"manager_name": "Other", "store_reference": "poc-store:202:other"},
        )
        other_headers = {"Authorization": f"Bearer {other_session.json()['access_token']}"}
        hidden = await async_client.get(
            f"/api/v1/workflow-results/{result['workflow_run_id']}",
            headers=other_headers,
        )
        assert hidden.status_code == 404
    finally:
        get_workflow_input_provider.cache_clear()
        get_workflow_rate_limiter.cache_clear()
        await demo_store_profile_repository.reset()
        await demo_workflow_result_repository.reset()
