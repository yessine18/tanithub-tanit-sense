import pytest
from httpx import AsyncClient

from tanit_sense.simulation.scenarios import load_simulation_dataset


@pytest.mark.asyncio
async def test_dashboard_exposes_phase_one_simulation_experience(
    async_client: AsyncClient,
) -> None:
    response = await async_client.get("/dashboard")

    assert response.status_code == 200
    assert "Simulation mode" in response.text
    assert "Store Decision Agent" in response.text
    assert "Simulated conversational insight" in response.text
    assert "Simulate final approval" in response.text
    assert "No direct ERP database coupling" in response.text
    assert "Register a new store" in response.text
    assert "Create simulated store agent" in response.text
    assert "Browser-session simulation only" in response.text
    assert "UX scenario" in response.text
    assert "scenarioCartPolicy" in response.text
    assert "cartPolicyNotice" in response.text
    assert "POC feedback" in response.text
    assert "Was the forecast state clear?" in response.text
    assert "This evaluates the interface only" in response.text


@pytest.mark.asyncio
async def test_dashboard_javascript_keeps_ai_and_purchasing_simulated(
    async_client: AsyncClient,
) -> None:
    response = await async_client.get("/dashboard/static/app.js")

    assert response.status_code == 200
    assert "No live AI service was called" in response.text
    assert "Review all cart lines first" in response.text
    assert "Simulated preferences saved" in response.text
    assert "updateCartLineDecision" in response.text
    assert "createOnboardedStore" in response.text
    assert "isPrototypeOnboarding" in response.text
    assert "No linked activity" in response.text
    assert "blocks cart approval" in response.text
    assert 'simulateApproval").disabled = !state.model.cartAllowed' in response.text
    assert "feedbackPasses" in response.text
    assert "canBeUsedAsDemandEvidence: false" in response.text
    assert "authorizesPurchase: false" in response.text


@pytest.mark.asyncio
async def test_dashboard_exposes_every_controlled_simulation_scenario(
    async_client: AsyncClient,
) -> None:
    response = await async_client.get("/dashboard/static/poc-data.js")
    assert response.status_code == 200

    dataset = load_simulation_dataset()
    for scenario in dataset.scenarios:
        assert f'id: "{scenario.scenario_id}"' in response.text

    assert (
        "Cart proposal blocked · resolve the evidence state first"
        in (await async_client.get("/dashboard/static/app.js")).text
    )
