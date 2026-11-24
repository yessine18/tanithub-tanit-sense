from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.forecasting.backtest import BacktestReport
from tanit_sense.forecasting.evaluation_policy import (
    DriftCheckResult,
    EvaluationPolicyStatus,
    ForecastEvaluationReleasePolicy,
    ReleaseGateState,
    StatisticalValidationResult,
    ThresholdDirection,
    evaluate_release_readiness,
)
from tanit_sense.forecasting.outcome_evaluation import (
    OutcomeSourceChannel,
    PairedForecastComparisonReport,
)

TENANT_ID = UUID("11111111-1111-1111-1111-111111111111")
NOW = datetime(2026, 11, 24, 10, tzinfo=UTC)


def _report(cohort: str, *, sample_count: int = 50) -> PairedForecastComparisonReport:
    return PairedForecastComparisonReport(
        tenant_id=TENANT_ID,
        cohort=cohort,
        evaluated_at=NOW,
        sample_count=sample_count,
        bi_report=BacktestReport(
            series_name=f"{cohort}:bi",
            total_points_evaluated=sample_count,
            wmape_pct=20,
            bias_pct=8,
            rmse=12,
            tolerance_coverage_pct=60,
        ),
        hybrid_report=BacktestReport(
            series_name=f"{cohort}:hybrid",
            total_points_evaluated=sample_count,
            wmape_pct=16,
            bias_pct=4,
            rmse=9,
            tolerance_coverage_pct=70,
        ),
        bi_p90_upper_coverage_pct=82,
        hybrid_p90_upper_coverage_pct=92,
        hybrid_minus_bi_wmape_pct=-4,
        hybrid_minus_bi_rmse=-3,
        hybrid_minus_bi_absolute_bias_pct=-4,
        hybrid_minus_bi_p90_coverage_pct=10,
        bi_model_versions={"bi-v1"},
        hybrid_model_versions={"hybrid-v1"},
        outcome_source_channels={OutcomeSourceChannel.BI_APPROVED_OUTCOME},
        limitations=["Owner review remains required"],
    )


def _policy(*, status: EvaluationPolicyStatus = EvaluationPolicyStatus.APPROVED):
    approval = (
        {"approved_by_user_id": uuid4(), "approved_at": NOW}
        if status == EvaluationPolicyStatus.APPROVED
        else {}
    )
    return ForecastEvaluationReleasePolicy(
        policy_version="proposed-v1",
        status=status,
        overall_cohort="ALL",
        required_cohorts={"ALL", "COLD_START"},
        min_total_samples=40,
        min_samples_per_cohort=10,
        max_evidence_age_days=30,
        expected_bi_model_version="bi-v1",
        expected_hybrid_model_version="hybrid-v1",
        max_hybrid_wmape_regression_pct=0,
        max_hybrid_absolute_bias_regression_pct=0,
        min_hybrid_p90_coverage_pct=85,
        required_drift_checks={"market_features"},
        require_statistical_validation=True,
        **approval,
    )


def _drift(*, value: float = 0.1) -> DriftCheckResult:
    return DriftCheckResult(
        tenant_id=TENANT_ID,
        check_name="market_features",
        cohort="ALL",
        metric_name="approved_drift_metric",
        metric_value=value,
        threshold_value=0.2,
        threshold_direction=ThresholdDirection.MAXIMUM_ALLOWED,
        reference_window_start=date(2026, 9, 1),
        reference_window_end=date(2026, 9, 30),
        current_window_start=date(2026, 10, 1),
        current_window_end=date(2026, 10, 31),
        evaluated_at=NOW,
        source_version="drift-v1",
        provenance_ref="evaluation:drift:1",
    )


def _statistics(cohort: str, *, passed: bool = True) -> StatisticalValidationResult:
    return StatisticalValidationResult(
        tenant_id=TENANT_ID,
        cohort=cohort,
        method_name="stakeholder-approved-method",
        criterion="Configured comparison criterion",
        passed=passed,
        sample_count=50,
        evaluated_at=NOW,
        source_version="stats-v1",
        provenance_ref=f"evaluation:statistics:{cohort}",
    )


def test_passing_evidence_is_only_eligible_for_owner_review() -> None:
    decision = evaluate_release_readiness(
        tenant_id=TENANT_ID,
        policy=_policy(),
        reports=[_report("ALL"), _report("COLD_START", sample_count=15)],
        drift_checks=[_drift()],
        statistical_validations=[_statistics("ALL"), _statistics("COLD_START")],
        evaluated_at=NOW,
    )

    assert decision.state == ReleaseGateState.ELIGIBLE_FOR_OWNER_REVIEW
    assert decision.reason_codes == []
    assert decision.human_owner_review_required is True
    assert decision.automatic_release_permitted is False
    assert decision.production_release_authorized is False


def test_draft_policy_and_missing_cohort_block_review() -> None:
    decision = evaluate_release_readiness(
        tenant_id=TENANT_ID,
        policy=_policy(status=EvaluationPolicyStatus.DRAFT),
        reports=[_report("ALL")],
        drift_checks=[_drift()],
        statistical_validations=[_statistics("ALL")],
        evaluated_at=NOW,
    )

    assert decision.state == ReleaseGateState.BLOCKED
    assert "POLICY_NOT_APPROVED" in decision.reason_codes
    assert "MISSING_COHORT:COLD_START" in decision.reason_codes


def test_sample_performance_drift_and_statistics_fail_closed() -> None:
    bad_report = _report("ALL", sample_count=5).model_copy(
        update={
            "hybrid_minus_bi_wmape_pct": 1.0,
            "hybrid_minus_bi_absolute_bias_pct": 2.0,
            "hybrid_p90_upper_coverage_pct": 80.0,
        }
    )
    decision = evaluate_release_readiness(
        tenant_id=TENANT_ID,
        policy=_policy(),
        reports=[bad_report, _report("COLD_START", sample_count=15)],
        drift_checks=[_drift(value=0.3)],
        statistical_validations=[_statistics("ALL", passed=False), _statistics("COLD_START")],
        evaluated_at=NOW,
    )

    assert decision.state == ReleaseGateState.BLOCKED
    assert "INSUFFICIENT_TOTAL_SAMPLES" in decision.reason_codes
    assert "WMAPE_REGRESSION_LIMIT_EXCEEDED:ALL" in decision.reason_codes
    assert "ABSOLUTE_BIAS_REGRESSION_LIMIT_EXCEEDED:ALL" in decision.reason_codes
    assert "P90_COVERAGE_BELOW_MINIMUM:ALL" in decision.reason_codes
    assert "DRIFT_THRESHOLD_FAILED:market_features" in decision.reason_codes
    assert "STATISTICAL_VALIDATION_FAILED:ALL" in decision.reason_codes


def test_model_version_and_tenant_mismatch_are_blocked() -> None:
    mismatched = _report("ALL").model_copy(
        update={"tenant_id": uuid4(), "hybrid_model_versions": {"hybrid-v2"}}
    )
    decision = evaluate_release_readiness(
        tenant_id=TENANT_ID,
        policy=_policy(),
        reports=[mismatched, _report("COLD_START", sample_count=15)],
        drift_checks=[_drift()],
        statistical_validations=[_statistics("ALL"), _statistics("COLD_START")],
        evaluated_at=NOW,
    )

    assert "REPORT_TENANT_MISMATCH" in decision.reason_codes
    assert "HYBRID_MODEL_VERSION_MISMATCH:ALL" in decision.reason_codes


def test_approved_policy_requires_owner_and_overall_cohort() -> None:
    with pytest.raises(ValidationError, match="owner and timestamp"):
        ForecastEvaluationReleasePolicy(
            **_policy().model_dump(exclude={"policy_id", "approved_by_user_id", "approved_at"}),
            approved_by_user_id=None,
            approved_at=None,
        )

    with pytest.raises(ValidationError, match="overall_cohort"):
        ForecastEvaluationReleasePolicy(
            **_policy().model_dump(exclude={"policy_id", "required_cohorts"}),
            required_cohorts={"COLD_START"},
        )
