import pytest
from httpx import AsyncClient

from tanit_sense.api.main import app
from tanit_sense.api.v1.health import ReadinessResponse, get_readiness_probe


class _ReadyProbe:
    async def check(self) -> ReadinessResponse:
        return ReadinessResponse(status="ready", database="ready", redis="ready")


class _UnavailableProbe:
    async def check(self) -> ReadinessResponse:
        return ReadinessResponse(status="not_ready", database="ready", redis="unavailable")


@pytest.mark.asyncio
async def test_api_health_endpoint(async_client: AsyncClient):
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == "0.1.0"


@pytest.mark.asyncio
async def test_api_readiness_endpoint(async_client: AsyncClient):
    app.dependency_overrides[get_readiness_probe] = _ReadyProbe
    try:
        response = await async_client.get("/api/v1/health/ready")
        assert response.status_code == 200
        assert response.json() == {
            "status": "ready",
            "database": "ready",
            "redis": "ready",
        }
    finally:
        app.dependency_overrides.pop(get_readiness_probe, None)


@pytest.mark.asyncio
async def test_api_readiness_fails_closed_when_dependency_is_unavailable(
    async_client: AsyncClient,
):
    app.dependency_overrides[get_readiness_probe] = _UnavailableProbe
    try:
        response = await async_client.get("/api/v1/health/ready")
        assert response.status_code == 503
        assert response.json()["status"] == "not_ready"
        assert response.json()["redis"] == "unavailable"
    finally:
        app.dependency_overrides.pop(get_readiness_probe, None)
