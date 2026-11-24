"""Governed real-outcome contracts for future BI and hybrid forecast evaluation."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.forecasting.backtest import BacktestReport, evaluate_prediction_series


class OutcomeSourceChannel(StrEnum):
    """Approved label channels; direct ERP/POS ingestion is intentionally absent."""

    BI_APPROVED_OUTCOME = "BI_APPROVED_OUTCOME"
    TANITHUB_PLATFORM = "TANITHUB_PLATFORM"
    APPROVED_INTAKE_EXPORT = "APPROVED_INTAKE_EXPORT"


class OutcomeFinality(StrEnum):
    PARTIAL = "PARTIAL"
    FINAL = "FINAL"
    REVISED_FINAL = "REVISED_FINAL"


class GovernedDemandOutcome(VersionedContract):
    """One observed store-SKU outcome that may later become an evaluation label."""

    outcome_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    period_start: date
    period_end: date
    actual_units: float = Field(ge=0.0)
    observed_at: AwareDateTime
    source_channel: OutcomeSourceChannel
    source_version: str = Field(min_length=1, max_length=120)
    provenance_ref: str = Field(min_length=1, max_length=500)
    finality: OutcomeFinality
    is_synthetic: bool = False
    unit: Literal["units"] = "units"

    @model_validator(mode="after")
    def validate_period_and_observation(self) -> GovernedDemandOutcome:
        if self.period_end < self.period_start:
            raise ValueError("period_end cannot precede period_start")
        if self.observed_at.date() < self.period_end:
            raise ValueError("observed_at cannot precede the completed outcome period")
        return self


class PairedForecastEvaluationSample(VersionedContract):
    """A leakage-safe BI/hybrid pair evaluated against the same governed outcome."""

    sample_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    outcome_id: UUID
    period_start: date
    period_end: date
    actual_units: float = Field(ge=0.0)
    outcome_observed_at: AwareDateTime
    outcome_source_channel: OutcomeSourceChannel
    outcome_source_version: str = Field(min_length=1, max_length=120)
    outcome_provenance_ref: str = Field(min_length=1, max_length=500)
    outcome_finality: OutcomeFinality
    outcome_is_synthetic: bool = False
    bi_forecast_id: UUID
    hybrid_forecast_id: UUID
    bi_generated_at: AwareDateTime
    hybrid_generated_at: AwareDateTime
    bi_data_cutoff: date
    hybrid_data_cutoff: date
    bi_model_version: str = Field(min_length=1, max_length=120)
    hybrid_model_version: str = Field(min_length=1, max_length=120)
    bi_p50_units: float = Field(ge=0.0)
    bi_p90_units: float = Field(ge=0.0)
    hybrid_p50_units: float = Field(ge=0.0)
    hybrid_p90_units: float = Field(ge=0.0)
    cohort_tags: dict[str, str] = Field(default_factory=dict)
    unit: Literal["units"] = "units"

    @model_validator(mode="after")
    def validate_pairing_and_no_leakage(self) -> PairedForecastEvaluationSample:
        if self.period_end < self.period_start:
            raise ValueError("period_end cannot precede period_start")
        if self.outcome_observed_at.date() < self.period_end:
            raise ValueError("outcome must be observed after the evaluated period")
        if self.bi_generated_at.date() > self.period_start:
            raise ValueError("BI forecast must be generated before the evaluated period")
        if self.hybrid_generated_at.date() > self.period_start:
            raise ValueError("hybrid forecast must be generated before the evaluated period")
        if self.bi_data_cutoff > self.bi_generated_at.date():
            raise ValueError("BI data cutoff cannot follow BI generation")
        if self.hybrid_data_cutoff > self.hybrid_generated_at.date():
            raise ValueError("hybrid data cutoff cannot follow hybrid generation")
        if self.bi_p90_units < self.bi_p50_units:
            raise ValueError("BI p90 must be greater than or equal to BI p50")
        if self.hybrid_p90_units < self.hybrid_p50_units:
            raise ValueError("hybrid p90 must be greater than or equal to hybrid p50")
        return self


class PairedForecastComparisonReport(VersionedContract):
    """Separate BI/hybrid accuracy reports plus transparent paired deltas."""

    tenant_id: UUID
    cohort: str = Field(min_length=1, max_length=120)
    evaluated_at: AwareDateTime
    sample_count: int = Field(ge=1)
    bi_report: BacktestReport
    hybrid_report: BacktestReport
    bi_p90_upper_coverage_pct: float = Field(ge=0.0, le=100.0)
    hybrid_p90_upper_coverage_pct: float = Field(ge=0.0, le=100.0)
    hybrid_minus_bi_wmape_pct: float
    hybrid_minus_bi_rmse: float
    hybrid_minus_bi_absolute_bias_pct: float
    hybrid_minus_bi_p90_coverage_pct: float
    bi_model_versions: set[str] = Field(min_length=1)
    hybrid_model_versions: set[str] = Field(min_length=1)
    outcome_source_channels: set[OutcomeSourceChannel]
    outcome_labels_available: Literal[True] = True
    synthetic_only: Literal[False] = False
    manager_feedback_used_as_demand_label: Literal[False] = False
    model_selection_claims_permitted: Literal[False] = False
    limitations: list[str] = Field(default_factory=list, min_length=1, max_length=20)


def build_paired_evaluation_sample(
    *,
    outcome: GovernedDemandOutcome,
    bi_forecast_id: UUID,
    hybrid_forecast_id: UUID,
    bi_generated_at: AwareDateTime,
    hybrid_generated_at: AwareDateTime,
    bi_data_cutoff: date,
    hybrid_data_cutoff: date,
    bi_model_version: str,
    hybrid_model_version: str,
    bi_p50_units: float,
    bi_p90_units: float,
    hybrid_p50_units: float,
    hybrid_p90_units: float,
    cohort_tags: dict[str, str] | None = None,
) -> PairedForecastEvaluationSample:
    """Copy governed outcome provenance into an immutable paired evaluation sample."""

    return PairedForecastEvaluationSample(
        tenant_id=outcome.tenant_id,
        store_id=outcome.store_id,
        sku_bcu=outcome.sku_bcu,
        outcome_id=outcome.outcome_id,
        period_start=outcome.period_start,
        period_end=outcome.period_end,
        actual_units=outcome.actual_units,
        outcome_observed_at=outcome.observed_at,
        outcome_source_channel=outcome.source_channel,
        outcome_source_version=outcome.source_version,
        outcome_provenance_ref=outcome.provenance_ref,
        outcome_finality=outcome.finality,
        outcome_is_synthetic=outcome.is_synthetic,
        bi_forecast_id=bi_forecast_id,
        hybrid_forecast_id=hybrid_forecast_id,
        bi_generated_at=bi_generated_at,
        hybrid_generated_at=hybrid_generated_at,
        bi_data_cutoff=bi_data_cutoff,
        hybrid_data_cutoff=hybrid_data_cutoff,
        bi_model_version=bi_model_version,
        hybrid_model_version=hybrid_model_version,
        bi_p50_units=bi_p50_units,
        bi_p90_units=bi_p90_units,
        hybrid_p50_units=hybrid_p50_units,
        hybrid_p90_units=hybrid_p90_units,
        cohort_tags=cohort_tags or {},
    )


def _p90_upper_coverage(actuals: list[float], upper_predictions: list[float]) -> float:
    covered = sum(actual <= upper for actual, upper in zip(actuals, upper_predictions, strict=True))
    return round(covered / len(actuals) * 100.0, 2)


def evaluate_paired_forecasts(
    samples: list[PairedForecastEvaluationSample],
    *,
    tenant_id: UUID,
    cohort: str,
    evaluated_at: AwareDateTime,
) -> PairedForecastComparisonReport:
    """Compare paired predictions only when governed, final, real outcomes are present."""

    if not samples:
        raise ValueError("paired evaluation requires governed outcome samples")
    if any(sample.tenant_id != tenant_id for sample in samples):
        raise ValueError("cross-tenant samples cannot be evaluated together")
    if len({sample.outcome_id for sample in samples}) != len(samples):
        raise ValueError("duplicate outcome labels cannot be evaluated twice")
    if any(sample.outcome_is_synthetic for sample in samples):
        raise ValueError("synthetic outcomes cannot support forecast accuracy claims")
    if any(sample.outcome_finality == OutcomeFinality.PARTIAL for sample in samples):
        raise ValueError("partial outcomes cannot support forecast accuracy claims")

    actuals = [sample.actual_units for sample in samples]
    bi_p50 = [sample.bi_p50_units for sample in samples]
    hybrid_p50 = [sample.hybrid_p50_units for sample in samples]
    bi_report = evaluate_prediction_series(
        series_name=f"{cohort}:bi_baseline",
        actuals=actuals,
        predictions=bi_p50,
        outcome_labels_available=True,
    )
    hybrid_report = evaluate_prediction_series(
        series_name=f"{cohort}:hybrid",
        actuals=actuals,
        predictions=hybrid_p50,
        outcome_labels_available=True,
    )
    bi_coverage = _p90_upper_coverage(actuals, [sample.bi_p90_units for sample in samples])
    hybrid_coverage = _p90_upper_coverage(
        actuals,
        [sample.hybrid_p90_units for sample in samples],
    )

    return PairedForecastComparisonReport(
        tenant_id=tenant_id,
        cohort=cohort,
        evaluated_at=evaluated_at,
        sample_count=len(samples),
        bi_report=bi_report,
        hybrid_report=hybrid_report,
        bi_p90_upper_coverage_pct=bi_coverage,
        hybrid_p90_upper_coverage_pct=hybrid_coverage,
        hybrid_minus_bi_wmape_pct=round(hybrid_report.wmape_pct - bi_report.wmape_pct, 3),
        hybrid_minus_bi_rmse=round(hybrid_report.rmse - bi_report.rmse, 4),
        hybrid_minus_bi_absolute_bias_pct=round(
            abs(hybrid_report.bias_pct) - abs(bi_report.bias_pct),
            3,
        ),
        hybrid_minus_bi_p90_coverage_pct=round(hybrid_coverage - bi_coverage, 2),
        bi_model_versions={sample.bi_model_version for sample in samples},
        hybrid_model_versions={sample.hybrid_model_version for sample in samples},
        outcome_source_channels={sample.outcome_source_channel for sample in samples},
        limitations=[
            "Observed metric deltas do not authorize model selection or production rollout",
            "Cohort coverage, minimum sample size, drift, and statistical policy remain unapproved",
        ],
    )


__all__ = [
    "GovernedDemandOutcome",
    "OutcomeFinality",
    "OutcomeSourceChannel",
    "PairedForecastComparisonReport",
    "PairedForecastEvaluationSample",
    "build_paired_evaluation_sample",
    "evaluate_paired_forecasts",
]
