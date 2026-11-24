"""Evaluation and registry utilities for governed hybrid forecast results."""

from tanit_sense.forecasting.backtest import (
    BacktestReport,
    compute_accuracy_metrics,
    evaluate_prediction_series,
)
from tanit_sense.forecasting.evaluation_policy import (
    DriftCheckResult,
    EvaluationPolicyStatus,
    ForecastEvaluationReleasePolicy,
    ForecastReleaseGateDecision,
    ReleaseGateState,
    StatisticalValidationResult,
    ThresholdDirection,
    evaluate_release_readiness,
)
from tanit_sense.forecasting.market_features import (
    MarketFeatureReadinessReport,
    MarketFeatureStabilityReport,
    MarketFeatureState,
    MarketFeatureValue,
    MarketFeatureVector,
    build_market_feature_vector,
    compare_market_feature_vectors,
    evaluate_market_feature_readiness,
)
from tanit_sense.forecasting.outcome_evaluation import (
    GovernedDemandOutcome,
    OutcomeFinality,
    OutcomeSourceChannel,
    PairedForecastComparisonReport,
    PairedForecastEvaluationSample,
    build_paired_evaluation_sample,
    evaluate_paired_forecasts,
)
from tanit_sense.forecasting.registry import ModelArtifactMetadata, ModelRegistry

__all__ = [
    "BacktestReport",
    "DriftCheckResult",
    "EvaluationPolicyStatus",
    "ForecastEvaluationReleasePolicy",
    "ForecastReleaseGateDecision",
    "GovernedDemandOutcome",
    "ModelArtifactMetadata",
    "ModelRegistry",
    "MarketFeatureReadinessReport",
    "MarketFeatureStabilityReport",
    "MarketFeatureState",
    "MarketFeatureValue",
    "MarketFeatureVector",
    "OutcomeFinality",
    "OutcomeSourceChannel",
    "PairedForecastComparisonReport",
    "PairedForecastEvaluationSample",
    "ReleaseGateState",
    "StatisticalValidationResult",
    "ThresholdDirection",
    "build_market_feature_vector",
    "build_paired_evaluation_sample",
    "compare_market_feature_vectors",
    "compute_accuracy_metrics",
    "evaluate_prediction_series",
    "evaluate_release_readiness",
    "evaluate_market_feature_readiness",
    "evaluate_paired_forecasts",
]
