"""Rolling-origin cross-validation and accuracy SLA verification harness."""

from __future__ import annotations

from datetime import date

import numpy as np
from pydantic import BaseModel

from tanit_sense.forecasting.ensemble import DemandForecaster
from tanit_sense.forecasting.features import ExternalFeaturePoint


class BacktestReport(BaseModel):
    """Evaluation summary comparing forecast performance against policy SLA thresholds."""

    folds_evaluated: int
    total_points_evaluated: int
    wmape_pct: float
    bias_pct: float
    rmse: float
    tolerance_coverage_pct: float
    passes_wmape_threshold: bool
    passes_bias_threshold: bool
    passes_tolerance_threshold: bool
    passes_all_sla: bool


def compute_accuracy_metrics(
    actuals: list[float],
    predictions: list[float],
) -> tuple[float, float, float, float]:
    """Compute (WMAPE %, Bias %, RMSE, Tolerance Coverage %) safely."""
    if not actuals or len(actuals) != len(predictions):
        raise ValueError("actuals and predictions must be non-empty with equal length")

    act = np.array(actuals, dtype=float)
    pred = np.array(predictions, dtype=float)
    errors = pred - act
    abs_sum = float(np.sum(np.abs(act)))

    if abs_sum == 0.0:
        wmape = 0.0 if float(np.sum(np.abs(errors))) == 0.0 else 100.0
        bias = 0.0
    else:
        wmape = (float(np.sum(np.abs(errors))) / abs_sum) * 100.0
        bias = (float(np.sum(errors)) / abs_sum) * 100.0

    rmse = float(np.sqrt(np.mean(errors**2)))
    within_tol = np.abs(errors) <= np.maximum(1.0, 0.10 * np.abs(act))
    tol_rate = float(np.mean(within_tol) * 100.0)
    return round(wmape, 3), round(bias, 3), round(rmse, 4), round(tol_rate, 2)


def rolling_origin_backtest(
    *,
    dates: list[date],
    demand_series: list[float],
    horizon_days: int = 7,
    step_days: int = 7,
    min_train_days: int = 35,
    external_signals: dict[date, ExternalFeaturePoint] | None = None,
    use_prophet: bool = True,
) -> BacktestReport:
    """Execute leak-free expanding-window backtest over horizon_days steps."""
    if len(dates) != len(demand_series):
        raise ValueError("dates and demand_series must have identical length")

    all_actuals: list[float] = []
    all_preds: list[float] = []
    folds = 0

    cutoff = min_train_days
    while cutoff + horizon_days <= len(demand_series):
        train_dates = dates[:cutoff]
        train_series = demand_series[:cutoff]
        # Strictly pass historical signals only up to horizon end; DemandForecaster uses dates<=end
        dist = DemandForecaster.forecast(
            dates=train_dates,
            demand_series=train_series,
            horizon_days=horizon_days,
            external_signals=external_signals,
            use_prophet=use_prophet,
        )
        actual_slice = demand_series[cutoff : cutoff + horizon_days]
        all_actuals.extend(float(v) for v in actual_slice)
        all_preds.extend(dist.daily_p50)
        folds += 1
        cutoff += step_days

    if folds == 0:
        raise ValueError(
            f"Series too short ({len(demand_series)}) for min_train_days={min_train_days} "
            f"+ horizon_days={horizon_days}"
        )

    wmape, bias, rmse, tol_rate = compute_accuracy_metrics(all_actuals, all_preds)
    pass_wmape = wmape <= 22.0
    pass_bias = -2.0 <= bias <= 2.0
    pass_tol = tol_rate >= 85.0

    return BacktestReport(
        folds_evaluated=folds,
        total_points_evaluated=len(all_actuals),
        wmape_pct=wmape,
        bias_pct=bias,
        rmse=rmse,
        tolerance_coverage_pct=tol_rate,
        passes_wmape_threshold=pass_wmape,
        passes_bias_threshold=pass_bias,
        passes_tolerance_threshold=pass_tol,
        passes_all_sla=pass_wmape and pass_bias and pass_tol,
    )
