from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.forecasting.outcome_evaluation import (
    GovernedDemandOutcome,
    OutcomeFinality,
    OutcomeSourceChannel,
    build_paired_evaluation_sample,
    evaluate_paired_forecasts,
)

TENANT_ID = UUID("11111111-1111-1111-1111-111111111111")
STORE_ID = UUID("22222222-2222-2222-2222-222222222222")
GENERATED_AT = datetime(2026, 11, 1, 8, tzinfo=UTC)
OBSERVED_AT = datetime(2026, 11, 8, 10, tzinfo=UTC)


def _outcome(*, actual: float = 100, synthetic: bool = False) -> GovernedDemandOutcome:
    return GovernedDemandOutcome(
        tenant_id=TENANT_ID,
        store_id=STORE_ID,
        sku_bcu="SKU-1",
        period_start=date(2026, 11, 1),
        period_end=date(2026, 11, 7),
        actual_units=actual,
        observed_at=OBSERVED_AT,
        source_channel=OutcomeSourceChannel.BI_APPROVED_OUTCOME,
        source_version="bi-outcome-v1",
        provenance_ref=f"approved:outcome:{uuid4()}",
        finality=OutcomeFinality.FINAL,
        is_synthetic=synthetic,
    )


def _sample(*, actual: float, bi: float, hybrid: float, synthetic: bool = False):
    return build_paired_evaluation_sample(
        outcome=_outcome(actual=actual, synthetic=synthetic),
        bi_forecast_id=uuid4(),
        hybrid_forecast_id=uuid4(),
        bi_generated_at=GENERATED_AT,
        hybrid_generated_at=GENERATED_AT,
        bi_data_cutoff=date(2026, 10, 31),
        hybrid_data_cutoff=date(2026, 10, 31),
        bi_model_version="bi-v1",
        hybrid_model_version="hybrid-v1",
        bi_p50_units=bi,
        bi_p90_units=bi + 20,
        hybrid_p50_units=hybrid,
        hybrid_p90_units=hybrid + 20,
        cohort_tags={"store_lifecycle": "ACTIVE"},
    )


def test_outcome_contract_preserves_scope_provenance_and_finality() -> None:
    outcome = _outcome()

    assert outcome.source_channel == OutcomeSourceChannel.BI_APPROVED_OUTCOME
    assert outcome.finality == OutcomeFinality.FINAL
    assert outcome.is_synthetic is False
    assert outcome.unit == "units"


def test_outcome_observation_cannot_precede_completed_period() -> None:
    with pytest.raises(ValidationError, match="completed outcome period"):
        GovernedDemandOutcome(
            **_outcome().model_dump(exclude={"outcome_id", "observed_at"}),
            observed_at=datetime(2026, 11, 6, 10, tzinfo=UTC),
        )


def test_paired_sample_blocks_forecast_leakage() -> None:
    with pytest.raises(ValidationError, match="generated before"):
        build_paired_evaluation_sample(
            outcome=_outcome(),
            bi_forecast_id=uuid4(),
            hybrid_forecast_id=uuid4(),
            bi_generated_at=datetime(2026, 11, 2, 8, tzinfo=UTC),
            hybrid_generated_at=GENERATED_AT,
            bi_data_cutoff=date(2026, 11, 1),
            hybrid_data_cutoff=date(2026, 10, 31),
            bi_model_version="bi-v1",
            hybrid_model_version="hybrid-v1",
            bi_p50_units=90,
            bi_p90_units=110,
            hybrid_p50_units=95,
            hybrid_p90_units=115,
        )


def test_real_final_pairs_compare_bi_and_hybrid_separately() -> None:
    samples = [
        _sample(actual=100, bi=80, hybrid=95),
        _sample(actual=120, bi=100, hybrid=115),
    ]

    report = evaluate_paired_forecasts(
        samples,
        tenant_id=TENANT_ID,
        cohort="active-stores",
        evaluated_at=OBSERVED_AT,
    )

    assert report.bi_report.total_points_evaluated == 2
    assert report.hybrid_report.wmape_pct < report.bi_report.wmape_pct
    assert report.hybrid_minus_bi_wmape_pct < 0
    assert report.outcome_labels_available is True
    assert report.manager_feedback_used_as_demand_label is False
    assert report.model_selection_claims_permitted is False


def test_synthetic_partial_cross_tenant_and_duplicate_labels_are_blocked() -> None:
    synthetic = _sample(actual=100, bi=90, hybrid=95, synthetic=True)
    with pytest.raises(ValueError, match="synthetic outcomes"):
        evaluate_paired_forecasts(
            [synthetic],
            tenant_id=TENANT_ID,
            cohort="test",
            evaluated_at=OBSERVED_AT,
        )

    partial = _sample(actual=100, bi=90, hybrid=95).model_copy(
        update={"outcome_finality": OutcomeFinality.PARTIAL}
    )
    with pytest.raises(ValueError, match="partial outcomes"):
        evaluate_paired_forecasts(
            [partial],
            tenant_id=TENANT_ID,
            cohort="test",
            evaluated_at=OBSERVED_AT,
        )

    other_tenant = _sample(actual=100, bi=90, hybrid=95).model_copy(update={"tenant_id": uuid4()})
    with pytest.raises(ValueError, match="cross-tenant"):
        evaluate_paired_forecasts(
            [other_tenant],
            tenant_id=TENANT_ID,
            cohort="test",
            evaluated_at=OBSERVED_AT,
        )

    duplicate = _sample(actual=100, bi=90, hybrid=95)
    with pytest.raises(ValueError, match="duplicate outcome"):
        evaluate_paired_forecasts(
            [duplicate, duplicate.model_copy(update={"sample_id": uuid4()})],
            tenant_id=TENANT_ID,
            cohort="test",
            evaluated_at=OBSERVED_AT,
        )
