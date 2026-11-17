"""Unit tests for n8n automation and webhook integration endpoints."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from tanit_sense.api.main import app


@pytest.mark.asyncio
async def test_automation_status_endpoint() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/automation/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "OPERATIONAL"
        assert data["n8n_integration_enabled"] is True
        assert data["no_private_credentials_required"] is True
        assert data["active_workflows_count"] >= 4
        assert len(data["workflows"]) >= 4


@pytest.mark.asyncio
async def test_automation_trigger_batch_run() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/v1/automation/trigger-run", json={"dry_run": True})
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "COMPLETED"
        assert data["stores_evaluated"] > 0
        assert data["skus_scanned"] > 0
        assert "run_id" in data


@pytest.mark.asyncio
async def test_automation_simulation_and_event_log() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        sim_resp = await client.post(
            "/api/v1/automation/simulate-event",
            params={"event_type": "RESTOCK_CARD_DISPATCHED"},
        )
        assert sim_resp.status_code == 200
        sim_data = sim_resp.json()
        assert sim_data["status"] == "SIMULATED"
        assert sim_data["event_type"] == "RESTOCK_CARD_DISPATCHED"

        events_resp = await client.get("/api/v1/automation/events", params={"limit": 5})
        assert events_resp.status_code == 200
        events = events_resp.json()
        assert len(events) >= 1
        assert any(e["event_type"] == "RESTOCK_CARD_DISPATCHED" for e in events)


@pytest.mark.asyncio
async def test_get_n8n_workflow_template() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/automation/workflow-template")
        assert resp.status_code == 200
        wf = resp.json()
        assert "nodes" in wf
        assert "connections" in wf
        assert any(
            "Schedule" in n.get("name", "") or "Trigger" in n.get("name", "") for n in wf["nodes"]
        )
