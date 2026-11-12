"""Unit tests for Milestone 2 time-series forecasting, anti-leakage, backtesting, and MLflow."""

from __future__ import annotations

import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

from tanit_sense.domain.taxonomy import DemandCategory
from tanit_sense.forecasting import (
    DemandForecaster,
    ExternalFeaturePoint,
    ModelRegistry,
    build_lag_feature_matrix,
    croston_sba_forecast,
    ewma_forecast,
    naive_forecast,
    rolling_origin_backtest,
    seasonal_naive_forecast,
)
from tanit_sense.forecasting.backtest import compute_accuracy_metrics
from tanit_sense.forecasting.features import build_feature_row


def _date_range(start: date, n: int) -> list[date]:
    return [start + timedelta(days=i) for i in range(n)]


def test_lag_features_prevent_temporal_leakage() -> None:
    dates = _date_range(date(2026, 9, 1), 25)
    series_a = [float(10 + (i % 5)) for i in range(25)]
    series_b = series_a[:15] + [999.0] * 10

    x_a, y_a, dt_a = build_lag_feature_matrix(dates, series_a, min_history_start=1)
    x_b, y_b, dt_b = build_lag_feature_matrix(dates, series_b, min_history_start=1)

    # First 14 rows predict indices 1..14 strictly from prefix indices < 15 -> must be identical!
    np.testing.assert_allclose(x_a[:14], x_b[:14])
    np.testing.assert_allclose(y_a[:14], y_b[:14])
    assert dt_a[:14] == dt_b[:14]

    # Single-step feature row strictly requires non-empty prefix & payday neutralization when absent
    row = build_feature_row(target_date=date(2026, 9, 26), history_prefix=[10.0, 12.0, 14.0])
    assert len(row) == 12
    assert row[0] == pytest.approx(14.0)  # lag_1 == most recent history element


def test_baselines_and_quantile_monotonicity() -> None:
    series = [8.0, 10.0, 9.0, 11.0, 12.0, 14.0, 10.0, 9.0, 11.0, 13.0]
    for fn in (naive_forecast, seasonal_naive_forecast, ewma_forecast):
        dist = fn(series, horizon_days=7)
        assert dist.horizon_days == 7
        for p10, p50, p90 in zip(dist.daily_p10, dist.daily_p50, dist.daily_p90, strict=True):
            assert 0.0 <= p10 <= p50 <= p90


def test_cod_return_rate_netting() -> None:
    series = [10.0] * 21
    gross = ewma_forecast(series, horizon_days=7, cod_return_rate=0.0)
    netted = ewma_forecast(series, horizon_days=7, cod_return_rate=0.20)
    assert netted.total_p50 == pytest.approx(gross.total_p50 * 0.80, rel=1e-3)


def test_syntetos_boylan_routing_across_all_quadrants() -> None:
    start = date(2026, 8, 1)

    # Smooth: daily positive sales, low CV^2
    smooth_dates = _date_range(start, 45)
    smooth_series = [10.0 + 1.5 * math.sin(2 * math.pi * i / 7.0) for i in range(45)]
    smooth_dist = DemandForecaster.forecast(
        dates=smooth_dates,
        demand_series=smooth_series,
        horizon_days=7,
        use_prophet=True,
    )
    assert smooth_dist.demand_category == DemandCategory.SMOOTH
    assert smooth_dist.model_name == "PROPHET_XGBOOST_ENSEMBLE"
    assert smooth_dist.total_p50 > 0.0

    # Trend fallback (use_prophet=False)
    trend_dist = DemandForecaster.forecast(
        dates=smooth_dates,
        demand_series=smooth_series,
        horizon_days=7,
        use_prophet=False,
    )
    assert trend_dist.model_name == "TREND_XGBOOST_ENSEMBLE"

    # Erratic: dense positive demand, high variance (CV^2 >= 0.49)
    erratic_series = [2.0 if i % 2 == 0 else 28.0 for i in range(45)]
    erratic_dist = DemandForecaster.forecast(
        dates=smooth_dates,
        demand_series=erratic_series,
        horizon_days=7,
    )
    assert erratic_dist.demand_category == DemandCategory.ERRATIC
    assert erratic_dist.model_name == "XGBOOST_HUBER"

    # Intermittent: sparse arrivals, uniform sizes (ADI >= 1.32, CV^2 < 0.49)
    intermittent_series = [5.0 if i % 4 == 0 else 0.0 for i in range(40)]
    int_dist = DemandForecaster.forecast(
        dates=_date_range(start, 40),
        demand_series=intermittent_series,
        horizon_days=7,
    )
    assert int_dist.demand_category == DemandCategory.INTERMITTENT
    assert int_dist.model_name == "CROSTON_SBA"

    # Lumpy: sparse arrivals + highly variable sizes
    lumpy_series = [20.0 if i % 10 == 0 else (2.0 if i % 5 == 0 else 0.0) for i in range(40)]
    lumpy_dist = DemandForecaster.forecast(
        dates=_date_range(start, 40),
        demand_series=lumpy_series,
        horizon_days=7,
    )
    assert lumpy_dist.demand_category == DemandCategory.LUMPY
    assert lumpy_dist.model_name == "CROSTON_SBA"


def test_croston_sba_zero_series_safe() -> None:
    dist = croston_sba_forecast([0.0] * 14, horizon_days=7)
    assert dist.total_p50 == 0.0
    assert dist.total_p90 == 0.0


def test_rolling_origin_backtest_and_metrics() -> None:
    wmape, bias, rmse, tol = compute_accuracy_metrics([10.0, 20.0], [11.0, 19.0])
    assert wmape == pytest.approx(6.667, abs=0.01)
    assert bias == pytest.approx(0.0)
    assert rmse == pytest.approx(1.0)
    assert tol == pytest.approx(100.0)

    dates = _date_range(date(2026, 7, 1), 63)
    signals = {
        d: ExternalFeaturePoint(
            date=d,
            temp_celsius=22.0,
            precipitation_mm=0.0,
            payday_multiplier=1.1 if d.day <= 5 else 1.0,
            social_trend_score=10.0,
        )
        for d in dates
    }
    series = [20.0 + 2.0 * math.sin(2 * math.pi * i / 7.0) for i in range(63)]
    report = rolling_origin_backtest(
        dates=dates,
        demand_series=series,
        horizon_days=7,
        step_days=7,
        min_train_days=35,
        external_signals=signals,
        use_prophet=False,
    )
    assert report.folds_evaluated == 4
    assert report.total_points_evaluated == 28
    assert report.passes_wmape_threshold is True
    assert report.passes_bias_threshold is True


def test_mlflow_registry_local_and_offline_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report = rolling_origin_backtest(
        dates=_date_range(date(2026, 8, 1), 49),
        demand_series=[15.0] * 49,
        horizon_days=7,
        step_days=7,
        min_train_days=35,
        use_prophet=False,
    )

    local_registry = ModelRegistry(
        tracking_uri=f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}",
        experiment_name="tanit-test-exp",
    )
    ok_meta = local_registry.log_backtest_run(
        model_name="TREND_XGBOOST_ENSEMBLE",
        model_version="0.1.0",
        demand_category=DemandCategory.SMOOTH,
        report=report,
        params={"horizon_days": 7},
    )
    assert ok_meta.logged_to_mlflow is True
    assert ok_meta.run_id is not None

    monkeypatch.setenv("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")
    monkeypatch.setenv("MLFLOW_HTTP_REQUEST_TIMEOUT", "1")
    bad_registry = ModelRegistry(
        tracking_uri="http://127.0.0.1:1/unreachable",
        experiment_name="tanit-test-exp",
    )
    offline_meta = bad_registry.log_backtest_run(
        model_name="TREND_XGBOOST_ENSEMBLE",
        model_version="0.1.0",
        demand_category=DemandCategory.SMOOTH,
        report=report,
    )
    assert offline_meta.logged_to_mlflow is False
    assert offline_meta.run_id is None
