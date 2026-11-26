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
    assert "simulated authenticated profile save" in response.text
    assert 'id="demoAuthStatus"' in response.text
    assert "Standalone mode remains browser-only" in response.text
    assert "UX scenario" in response.text
    assert "scenarioCartPolicy" in response.text
    assert "cartPolicyNotice" in response.text
    assert "POC feedback" in response.text
    assert "Was the forecast state clear?" in response.text
    assert "This evaluates the interface only" in response.text
    assert "Action required" in response.text
    assert "Resolved" in response.text
    assert "Explanation provenance" in response.text
    assert "Numerical boundary" in response.text
    assert "Reviewed lines" in response.text
    assert "Excluded lines" in response.text
    assert "does not create an idempotency key" in response.text
    assert "Freshness, decay, and provenance" in response.text
    assert "marketEvidenceSnapshot" in response.text
    assert "Market feature readiness proxies" in response.text
    assert "Unavailable · no outcome labels" in response.text
    assert "Waiting for governed real outcomes" in response.text
    assert "Manager feedback is never treated as observed demand" in response.text
    assert "Release gate: BLOCKED" in response.text
    assert "Passing every gate only enables human owner review" in response.text
    assert "Owner review and rollout readiness" in response.text
    assert "Waiting for eligible evidence" in response.text
    assert "Rollback target" in response.text
    assert "No live telemetry" in response.text
    assert 'class="skip-link" href="#mainContent"' in response.text
    assert 'id="sidebarBackdrop"' in response.text
    assert 'aria-describedby="modalDescription"' in response.text
    assert "Authenticated backend POC" in response.text
    assert 'id="runBackendWorkflow"' in response.text
    assert "Uncertainty upper bound (P90)" in response.text
    assert "External market evidence" in response.text
    assert "A draft cart may be prepared" in response.text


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
    assert "alert.auditHistory.push" in response.text
    assert "the condition remains active" in response.text
    assert 'resolve: "RESOLVED"' in response.text
    assert "function xaiEvidence(model)" in response.text
    assert '$("#xaiEvidenceRefs").textContent' in response.text
    assert "cartReasonOptions" in response.text
    assert "REASON SELECTED" in response.text
    assert "FINAL SIMULATION APPROVAL" in response.text
    assert "sim-web-v1" in response.text
    assert "Linear 48h" in response.text
    assert '$("#marketAccuracyState").textContent' in response.text
    assert 'button.setAttribute("aria-pressed"' in response.text
    assert 'button.setAttribute("aria-current", "page")' in response.text
    assert '["Uncertainty interval"' in response.text
    assert "function setSidebarOpen(open)" in response.text
    assert 'event.key === "Tab"' in response.text
    assert 'fetch("/api/v1/demo/session"' in response.text
    assert 'fetch("/api/v1/store/profile"' in response.text
    assert "Browser-only fallback active" in response.text
    assert "state.demoSession.access_token" in response.text
    assert 'backendWorkflowRequest("/api/v1/workflow-executions"' in response.text
    assert "refreshBackendWorkflowResult" in response.text
    assert "No quantity was invented as a fallback" in response.text
    assert "await persistDemoProfile(store)" in response.text


@pytest.mark.asyncio
async def test_dashboard_styles_include_responsive_accessibility_system(
    async_client: AsyncClient,
) -> None:
    response = await async_client.get("/dashboard/static/styles.css")

    assert response.status_code == 200
    assert ":focus-visible" in response.text
    assert "prefers-reduced-motion" in response.text
    assert ".sidebar-backdrop" in response.text
    assert ".empty-state" in response.text
    assert ".login-view.onboarding-active .login-story" in response.text
    assert ".backend-result-summary" in response.text
    assert ".backend-market-grid" in response.text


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
