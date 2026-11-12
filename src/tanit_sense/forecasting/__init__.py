"""Deterministic statistical and hybrid ML forecasting subsystem (INV-01)."""

from tanit_sense.forecasting.backtest import BacktestReport, rolling_origin_backtest
from tanit_sense.forecasting.baseline import (
    ForecastDistribution,
    ewma_forecast,
    naive_forecast,
    seasonal_naive_forecast,
)
from tanit_sense.forecasting.ensemble import (
    DemandForecaster,
    ProphetXGBoostEnsemble,
    forecast_erratic_xgboost,
)
from tanit_sense.forecasting.features import ExternalFeaturePoint, build_lag_feature_matrix
from tanit_sense.forecasting.intermittent import croston_sba_forecast
from tanit_sense.forecasting.registry import ModelArtifactMetadata, ModelRegistry

__all__ = [
    "BacktestReport",
    "DemandForecaster",
    "ExternalFeaturePoint",
    "ForecastDistribution",
    "ModelArtifactMetadata",
    "ModelRegistry",
    "ProphetXGBoostEnsemble",
    "build_lag_feature_matrix",
    "croston_sba_forecast",
    "ewma_forecast",
    "forecast_erratic_xgboost",
    "naive_forecast",
    "rolling_origin_backtest",
    "seasonal_naive_forecast",
]
