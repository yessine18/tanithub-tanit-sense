"""Deterministic candidate-to-forecast/XAI graph tests."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from tanit_sense.agents.forecast_xai_orchestrator import (
    DeterministicForecastXAIOrchestrator,
)
from tanit_sense.agents.tools import BIForecastResult, StoreCandidateContext
from tanit_sense.domain.candidate_readiness import (
    CandidateBlocker,
    CandidateReadinessResult,
    CandidateReadinessState,
)
from tanit_sense.domain.forecast_execution import DeterministicForecastExecutionState


def _ready() -> CandidateReadinessResult:
    tenant_id = uuid4()
    now = datetime(2026, 11, 25, 10, tzinfo=UTC)
    bi = BIForecastResult(
        tenant_id=tenant_id,
        store_id=tenant_id,
        sku_bcu="SKU-1",
        horizon_days=14,
        generated_at=now,
        data_cutoff=date(2026, 11, 25),
        valid_until=date(2026, 12, 9),
        model_version="bi-v1",
        p50_units=40,
        p90_units=60,
        confidence_score=0.8,
        confidence_definition="Test confidence",
        feature_families={"seasonality"},
    )
    candidate = StoreCandidateContext(
        tenant_id=tenant_id,
        store_id=tenant_id,
        sku_bcu="SKU-1",
        product_title="Test product",
        current_date=now.date(),
        bi_forecast=bi,
        current_on_hand=5,
        in_transit_units=2,
        committed_units=1,
        mean_lead_time_days=3,
        std_lead_time_days=0.5,
        carton_pack_qty=6,
        min_order_qty=12,
        unit_retail_price_tnd=40,
        wholesale_price_tnd=20,
        supplier_available_stock=100,
    )
    return CandidateReadinessResult(
        tenant_id=tenant_id,
        store_id=tenant_id,
        workflow_run_id=uuid4(),
        trace_id=uuid4(),
        evaluated_at=now,
        state=CandidateReadinessState.READY,
        candidate=candidate,
        source_references={"bi": "bi:test", "operational": "operational:test"},
    )


def _blocked() -> CandidateReadinessResult:
    tenant_id = uuid4()
    return CandidateReadinessResult(
        tenant_id=tenant_id,
        store_id=tenant_id,
        workflow_run_id=uuid4(),
        trace_id=uuid4(),
        evaluated_at=datetime.now(UTC),
        state=CandidateReadinessState.BLOCKED,
        blockers=[CandidateBlocker.NO_QUANTITATIVE_SOURCE],
        limitations=["No governed quantitative source"],
    )


@pytest.mark.asyncio
async def test_ready_candidate_runs_forecast_then_consistent_xai() -> None:
    readiness = _ready()
    result = await DeterministicForecastXAIOrchestrator().run(readiness)

    assert result.state == DeterministicForecastExecutionState.COMPLETED
    assert result.workflow_run_id == readiness.workflow_run_id
    assert result.trace_id == readiness.trace_id
    assert result.forecast is not None
    assert result.xai is not None
    assert result.forecast.final_p50_units == 40
    assert result.xai.interval_low_units == result.forecast.final_p50_units
    assert result.xai.interval_high_units == result.forecast.final_p90_units
    assert result.quantitative_output_produced is True
    assert result.llm_used is False
    assert result.alert_emitted is False
    assert result.cart_prepared is True
    assert result.cart_preparation is not None
    assert result.cart_preparation.proposal is not None
    assert result.cart_preparation.proposal.state.value == "DRAFT"
    assert result.cart_preparation.proposal.lines[0].decision.value == "PENDING"
    assert result.purchasing_authorized is False


@pytest.mark.asyncio
async def test_blocked_candidate_stops_before_forecast_and_xai() -> None:
    readiness = _blocked()
    result = await DeterministicForecastXAIOrchestrator().run(readiness)

    assert result.state == DeterministicForecastExecutionState.BLOCKED
    assert result.blockers == [CandidateBlocker.NO_QUANTITATIVE_SOURCE]
    assert result.forecast is None
    assert result.xai is None
    assert result.quantitative_output_produced is False
    assert result.llm_used is False
    assert result.cart_preparation is None
    assert result.cart_prepared is False


@pytest.mark.asyncio
async def test_graph_can_persist_result_through_create_only_port() -> None:
    readiness = _blocked()

    class _Writer:
        def __init__(self) -> None:
            self.saved = None

        async def save(self, *, tenant_id, result):
            assert tenant_id == readiness.tenant_id
            self.saved = result
            return result, True

    writer = _Writer()
    stored, created = await DeterministicForecastXAIOrchestrator().run_and_persist(
        readiness,
        repository=writer,
    )
    assert created is True
    assert writer.saved == stored
    assert stored.workflow_run_id == readiness.workflow_run_id
