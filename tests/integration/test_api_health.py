import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_api_health_endpoint(async_client: AsyncClient):
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == "0.1.0"


@pytest.mark.asyncio
async def test_api_readiness_endpoint(async_client: AsyncClient):
    response = await async_client.get("/api/v1/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert data == {
        "status": "contract_ready",
        "database": "unchecked",
        "redis": "unchecked",
    }
