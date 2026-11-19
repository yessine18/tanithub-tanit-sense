import pytest
from httpx import ASGITransport, AsyncClient

from tanit_sense.api.main import app


@pytest.mark.asyncio
async def test_alert_readiness_is_truthful_and_non_autonomous() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/automation/status")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "CONTRACT_READY"
    assert body["durable_store_configured"] is False
    assert body["channel_dispatch_configured"] is False
    assert body["autonomous_purchasing_enabled"] is False
    assert "SNOOZED" in body["supported_lifecycle"]
