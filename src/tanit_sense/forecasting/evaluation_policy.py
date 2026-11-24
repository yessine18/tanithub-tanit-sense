"""Configurable evidence gates for future forecast-model release review."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.forecasting.outcome_evaluation import PairedForecastComparisonReport


class EvaluationPolicyStatus(StrEnum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    RETIRED = "RETIRED"


class ThresholdDirection(StrEnum):
    MAXIMUM_ALLOWED = "MAXIMUM_ALLOWED"
    MINIMUM_REQUIRED = "MINIMUM_REQUIRED"


class ReleaseGateState(StrEnum):
    BLOCKED = "BLOCKED"
    ELIGIBLE_FOR_OWNER_REVIEW = "ELIGIBLE_FOR_OWNER_REVIEW"


class DriftCheckResult(VersionedContract):
    """One deterministic drift check evaluated against an explicit policy threshold."""

    tenant_id: UUID
    check_name: str = Field(min_length=1, max_length=120)
    cohort: str = Field(min_length=1, max_length=120)
    metric_name: str = Field(min_length=1, max_length=120)
    metric_value: float
    threshold_value: float
    threshold_direction: ThresholdDirection
    reference_window_start: date
    reference_window_end: date
    current_window_start: date
    current_window_end: date
    evaluated_at: AwareDateTime
    source_version: str = Field(min_length=1, max_length=120)
    provenance_ref: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_windows(self) -> DriftCheckResult:
        if self.reference_window_end < self.reference_window_start:
            raise ValueError("reference drift window is invalid")
        if self.current_window_end < self.current_window_start:
            raise ValueError("current drift window is invalid")
        if self.evaluated_at.date() < self.current_window_end:
            raise ValueError("drift evaluation cannot precede the current window")
        return self

    def passes_threshold(self) -> bool:
        if self.threshold_direction == ThresholdDirection.MAXIMUM_ALLOWED:
            return self.metric_value <= self.threshold_value
        return self.metric_value >= self.threshold_value


class StatisticalValidationResult(VersionedContract):
    """Externally reviewed statistical criterion; Step 14 does not choose its method."""

    tenant_id: UUID
    cohort: str = Field(min_length=1, max_length=120)
    method_name: str = Field(min_length=1, max_length=120)
    criterion: str = Field(min_length=1, max_length=240)
    passed: bool
    sample_count: int = Field(ge=1)
    evaluated_at: AwareDateTime
    source_version: str = Field(min_length=1, max_length=120)
    provenance_ref: str = Field(min_length=1, max_length=500)


class ForecastEvaluationReleasePolicy(VersionedContract):
    """Owner-approved thresholds; deliberately has no production defaults."""

    policy_id: UUID = Field(default_factory=uuid4)
    policy_version: str = Field(min_length=1, max_length=120)
    status: EvaluationPolicyStatus
    approved_by_user_id: UUID | None = None
    approved_at: AwareDateTime | None = None
    overall_cohort: str = Field(min_length=1, max_length=120)
    required_cohorts: set[str] = Field(min_length=1)
    min_total_samples: int = Field(ge=1)
    min_samples_per_cohort: int = Field(ge=1)
    max_evidence_age_days: int = Field(ge=0)
    expected_bi_model_version: str = Field(min_length=1, max_length=120)
    expected_hybrid_model_version: str = Field(min_length=1, max_length=120)
    max_hybrid_wmape_regression_pct: float = Field(ge=0.0)
    max_hybrid_absolute_bias_regression_pct: float = Field(ge=0.0)
    min_hybrid_p90_coverage_pct: float = Field(ge=0.0, le=100.0)
    required_drift_checks: set[str] = Field(min_length=1)
    require_statistical_validation: bool

    @model_validator(mode="after")
    def validate_approval_and_cohorts(self) -> ForecastEvaluationReleasePolicy:
        if self.status == EvaluationPolicyStatus.APPROVED:
            if self.approved_by_user_id is None or self.approved_at is None:
                raise ValueError("approved evaluation policy requires owner and timestamp")
        if self.overall_cohort not in self.required_cohorts:
            raise ValueError("overall_cohort must be included in required_cohorts")
        return self


class ForecastReleaseGateDecision(VersionedContract):
    """Evidence readiness only; never an autonomous production release."""

    decision_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    policy_id: UUID
    policy_version: str
    evaluated_at: AwareDateTime
    state: ReleaseGateState
    total_sample_count: int = Field(ge=0)
    reviewed_cohorts: list[str]
    reason_codes: list[str]
    human_owner_review_required: Literal[True] = True
    automatic_release_permitted: Literal[False] = False
    production_release_authorized: Literal[False] = False


def evaluate_release_readiness(
    *,
    tenant_id: UUID,
    policy: ForecastEvaluationReleasePolicy,
    reports: list[PairedForecastComparisonReport],
    drift_checks: list[DriftCheckResult],
    statistical_validations: list[StatisticalValidationResult],
    evaluated_at: AwareDateTime,
) -> ForecastReleaseGateDecision:
    """Apply an approved policy without inventing thresholds or authorizing release."""

    reasons: list[str] = []
    reports_by_cohort = {report.cohort: report for report in reports}

    if policy.status != EvaluationPolicyStatus.APPROVED:
        reasons.append("POLICY_NOT_APPROVED")
    if policy.approved_at is not None and policy.approved_at > evaluated_at:
        reasons.append("POLICY_APPROVAL_IN_FUTURE")
    if len(reports_by_cohort) != len(reports):
        reasons.append("DUPLICATE_COHORT_REPORT")
    if any(report.tenant_id != tenant_id for report in reports):
        reasons.append("REPORT_TENANT_MISMATCH")
    if any(check.tenant_id != tenant_id for check in drift_checks):
        reasons.append("DRIFT_TENANT_MISMATCH")
    if any(item.tenant_id != tenant_id for item in statistical_validations):
        reasons.append("STATISTICAL_TENANT_MISMATCH")

    for cohort in sorted(policy.required_cohorts):
        report = reports_by_cohort.get(cohort)
        if report is None:
            reasons.append(f"MISSING_COHORT:{cohort}")
            continue
        if report.sample_count < policy.min_samples_per_cohort:
            reasons.append(f"INSUFFICIENT_COHORT_SAMPLES:{cohort}")
        if (evaluated_at - report.evaluated_at).days > policy.max_evidence_age_days:
            reasons.append(f"STALE_COHORT_REPORT:{cohort}")
        if report.evaluated_at > evaluated_at:
            reasons.append(f"FUTURE_COHORT_REPORT:{cohort}")
        if report.bi_model_versions != {policy.expected_bi_model_version}:
            reasons.append(f"BI_MODEL_VERSION_MISMATCH:{cohort}")
        if report.hybrid_model_versions != {policy.expected_hybrid_model_version}:
            reasons.append(f"HYBRID_MODEL_VERSION_MISMATCH:{cohort}")
        if report.hybrid_minus_bi_wmape_pct > policy.max_hybrid_wmape_regression_pct:
            reasons.append(f"WMAPE_REGRESSION_LIMIT_EXCEEDED:{cohort}")
        if (
            report.hybrid_minus_bi_absolute_bias_pct
            > policy.max_hybrid_absolute_bias_regression_pct
        ):
            reasons.append(f"ABSOLUTE_BIAS_REGRESSION_LIMIT_EXCEEDED:{cohort}")
        if report.hybrid_p90_upper_coverage_pct < policy.min_hybrid_p90_coverage_pct:
            reasons.append(f"P90_COVERAGE_BELOW_MINIMUM:{cohort}")

    overall_report = reports_by_cohort.get(policy.overall_cohort)
    total_samples = overall_report.sample_count if overall_report is not None else 0
    if total_samples < policy.min_total_samples:
        reasons.append("INSUFFICIENT_TOTAL_SAMPLES")

    checks_by_name = {check.check_name: check for check in drift_checks}
    if len(checks_by_name) != len(drift_checks):
        reasons.append("DUPLICATE_DRIFT_CHECK")
    for check_name in sorted(policy.required_drift_checks):
        check = checks_by_name.get(check_name)
        if check is None:
            reasons.append(f"MISSING_DRIFT_CHECK:{check_name}")
        elif not check.passes_threshold():
            reasons.append(f"DRIFT_THRESHOLD_FAILED:{check_name}")
        elif (evaluated_at - check.evaluated_at).days > policy.max_evidence_age_days:
            reasons.append(f"STALE_DRIFT_CHECK:{check_name}")
        elif check.evaluated_at > evaluated_at:
            reasons.append(f"FUTURE_DRIFT_CHECK:{check_name}")

    if policy.require_statistical_validation:
        validations_by_cohort = {item.cohort: item for item in statistical_validations}
        if len(validations_by_cohort) != len(statistical_validations):
            reasons.append("DUPLICATE_STATISTICAL_VALIDATION")
        for cohort in sorted(policy.required_cohorts):
            validation = validations_by_cohort.get(cohort)
            if validation is None:
                reasons.append(f"MISSING_STATISTICAL_VALIDATION:{cohort}")
            elif not validation.passed:
                reasons.append(f"STATISTICAL_VALIDATION_FAILED:{cohort}")
            elif (evaluated_at - validation.evaluated_at).days > policy.max_evidence_age_days:
                reasons.append(f"STALE_STATISTICAL_VALIDATION:{cohort}")
            elif validation.evaluated_at > evaluated_at:
                reasons.append(f"FUTURE_STATISTICAL_VALIDATION:{cohort}")

    reasons = list(dict.fromkeys(reasons))
    state = ReleaseGateState.ELIGIBLE_FOR_OWNER_REVIEW if not reasons else ReleaseGateState.BLOCKED
    return ForecastReleaseGateDecision(
        tenant_id=tenant_id,
        policy_id=policy.policy_id,
        policy_version=policy.policy_version,
        evaluated_at=evaluated_at,
        state=state,
        total_sample_count=total_samples,
        reviewed_cohorts=sorted(reports_by_cohort),
        reason_codes=reasons,
    )


__all__ = [
    "DriftCheckResult",
    "EvaluationPolicyStatus",
    "ForecastEvaluationReleasePolicy",
    "ForecastReleaseGateDecision",
    "ReleaseGateState",
    "StatisticalValidationResult",
    "ThresholdDirection",
    "evaluate_release_readiness",
]
