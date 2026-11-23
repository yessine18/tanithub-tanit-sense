from __future__ import annotations

import httpx
import pytest
from pydantic import ValidationError

from tanit_sense.agents.dgx_client import DGXInferenceClient
from tanit_sense.agents.orchestrator import RestockOrchestrator
from tanit_sense.simulation.scenarios import SimulationDataset, load_simulation_dataset


def test_controlled_simulation_dataset_is_governed_and_complete() -> None:
    dataset = load_simulation_dataset()

    assert dataset.dataset_id == "tanit-sense-controlled-scenarios-v1"
    assert dataset.synthetic_only is True
    assert dataset.accuracy_claims_permitted is False
    assert len(dataset.scenarios) == 6
    assert len({scenario.scenario_id for scenario in dataset.scenarios}) == 6

    payload = dataset.model_dump()
    payload["accuracy_claims_permitted"] = True
    with pytest.raises(ValidationError, match="cannot support accuracy claims"):
        SimulationDataset.model_validate(payload)


@pytest.mark.asyncio
async def test_every_simulation_scenario_matches_its_expected_outcome() -> None:
    dataset = load_simulation_dataset()
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _request: httpx.Response(503))
    ) as http_client:
        orchestrator = RestockOrchestrator(
            dgx_client=DGXInferenceClient(
                base_url="http://10.100.0.2:8000/v1",
                http_client=http_client,
            ),
            min_confidence_threshold=0.60,
        )

        for scenario in dataset.scenarios:
            card = await orchestrator.run(scenario.candidate)
            expected = scenario.expected

            assert card.forecast.state == expected.forecast_state, scenario.scenario_id
            assert card.status == expected.card_status, scenario.scenario_id
            assert card.forecast.final_p50_units == pytest.approx(expected.final_p50_units)
            assert card.forecast.final_p90_units == pytest.approx(expected.final_p90_units)
            assert (card.forecast.bi_baseline_p50_units is not None) == expected.uses_bi_baseline

            if expected.cart_allowed:
                assert card.replenishment.is_restock_needed is True, scenario.scenario_id
                assert card.replenishment.recommended_quantity > 0, scenario.scenario_id
                assert (
                    card.replenishment.recommended_quantity % scenario.candidate.carton_pack_qty
                    == 0
                )
            if expected.replenishment_must_be_zero:
                assert card.replenishment.recommended_quantity == 0, scenario.scenario_id
            if expected.limitation_contains is not None:
                assert any(
                    expected.limitation_contains in limitation
                    for limitation in card.forecast.limitations
                ), scenario.scenario_id
