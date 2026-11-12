"""Syntetos-Boylan demand router, Two-Level Prophet + XGBoost ensemble, and Huber XGBoost."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd
from prophet import Prophet
from xgboost import XGBRegressor

from tanit_sense.domain.taxonomy import DemandCategory, SyntetosBoylanClassifier
from tanit_sense.forecasting.baseline import (
    ForecastDistribution,
    build_distribution_from_point,
    ewma_forecast,
)
from tanit_sense.forecasting.features import (
    ExternalFeaturePoint,
    build_feature_row,
    build_lag_feature_matrix,
)
from tanit_sense.forecasting.intermittent import croston_sba_forecast


def _linear_weekday_baseline(
    dates: list[date],
    y: list[float],
    horizon_days: int,
) -> tuple[list[float], list[float]]:
    """Fast deterministic trend + weekday additive baseline for short/offline runs."""
    arr = np.array(y, dtype=float)
    n = len(arr)
    x = np.arange(n, dtype=float)
    slope, intercept = np.polyfit(x, arr, 1) if n >= 3 else (0.0, float(np.mean(arr)))
    trend_in = intercept + slope * x

    # Compute bounded weekday offsets from detrended series
    residuals = arr - trend_in
    dow_offsets: dict[int, float] = {}
    for dow in range(7):
        vals = [residuals[i] for i, dt in enumerate(dates) if dt.weekday() == dow]
        dow_offsets[dow] = float(np.mean(vals)) if vals else 0.0

    yhat_in = [max(0.0, float(trend_in[i] + dow_offsets[dates[i].weekday()])) for i in range(n)]
    last_dt = dates[-1]
    yhat_fut = [
        max(
            0.0,
            float(
                (intercept + slope * (n + step))
                + dow_offsets[(last_dt + timedelta(days=step + 1)).weekday()]
            ),
        )
        for step in range(horizon_days)
    ]
    return yhat_in, yhat_fut


def _prophet_level1(
    dates: list[date],
    y: list[float],
    horizon_days: int,
) -> tuple[list[float], list[float]]:
    """Fit Level 1 Meta-Prophet decomposing trend, weekly seasonality, and yearly if >=365d."""
    df = pd.DataFrame({"ds": pd.to_datetime(dates), "y": [float(v) for v in y]})
    model = Prophet(
        daily_seasonality=False,
        weekly_seasonality=True,
        yearly_seasonality=len(dates) >= 365,
        changepoint_prior_scale=0.05,
    )
    model.fit(df)
    future = model.make_future_dataframe(periods=horizon_days, freq="D", include_history=True)
    forecast_df = model.predict(future)
    yhat_all = [max(0.0, float(val)) for val in forecast_df["yhat"].tolist()]
    n = len(dates)
    return yhat_all[:n], yhat_all[n:]


class ProphetXGBoostEnsemble:
    """Two-Level Hybrid Ensemble (ADR-0003): Level 1 Prophet + Level 2 XGBoost residuals."""

    @classmethod
    def forecast(
        cls,
        *,
        dates: list[date],
        series: list[float],
        horizon_days: int = 7,
        external_signals: dict[date, ExternalFeaturePoint] | None = None,
        cod_return_rate: float = 0.0,
        use_prophet: bool = True,
    ) -> ForecastDistribution:
        """Fit Level 1 trend/seasonality and Level 2 residual XGBoost over leak-free lags."""
        if len(dates) != len(series):
            raise ValueError("dates and series must have identical length")
        if len(series) < 14:
            return ewma_forecast(series, horizon_days, cod_return_rate=cod_return_rate)

        if use_prophet and len(series) >= 21:
            try:
                yhat_l1_in, yhat_l1_fut = _prophet_level1(dates, series, horizon_days)
            except Exception:
                yhat_l1_in, yhat_l1_fut = _linear_weekday_baseline(dates, series, horizon_days)
        else:
            yhat_l1_in, yhat_l1_fut = _linear_weekday_baseline(dates, series, horizon_days)

        residuals = [float(y) - float(yh) for y, yh in zip(series, yhat_l1_in, strict=True)]
        x_mat, y_full, aligned_dates = build_lag_feature_matrix(
            dates, series, external_signals, min_history_start=1
        )
        # Target for Level 2 is residual r(t) aligned strictly to indices [1..]
        r_target = np.array(residuals[1 : 1 + len(aligned_dates)], dtype=np.float64)

        reg = XGBRegressor(
            n_estimators=60,
            max_depth=3,
            learning_rate=0.08,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
            n_jobs=1,
        )
        reg.fit(x_mat, r_target)

        in_sample_r_hat = reg.predict(x_mat)
        in_sample_errors = y_full - np.maximum(
            0.0, np.array(yhat_l1_in[1:], dtype=float) + in_sample_r_hat
        )
        res_std = float(np.std(in_sample_errors)) if len(in_sample_errors) > 1 else 0.0

        sig_map = external_signals or {}
        history = [float(v) for v in series]
        last_dt = dates[-1]
        fut_preds: list[float] = []

        for step in range(horizon_days):
            target_dt = last_dt + timedelta(days=step + 1)
            row = build_feature_row(
                target_date=target_dt,
                history_prefix=history,
                signal=sig_map.get(target_dt),
            )
            r_hat = float(reg.predict(np.array([row], dtype=np.float64))[0])
            combined = max(0.0, float(yhat_l1_fut[step]) + r_hat)
            fut_preds.append(combined)
            history.append(combined)

        conf = min(0.95, 0.70 + (min(len(series), 90) / 360.0))
        return build_distribution_from_point(
            point_forecast=fut_preds,
            residual_std=res_std,
            demand_category=DemandCategory.SMOOTH,
            model_name="PROPHET_XGBOOST_ENSEMBLE" if use_prophet else "TREND_XGBOOST_ENSEMBLE",
            confidence_score=conf,
            cod_return_rate=cod_return_rate,
        )


def forecast_erratic_xgboost(
    *,
    dates: list[date],
    series: list[float],
    horizon_days: int = 7,
    external_signals: dict[date, ExternalFeaturePoint] | None = None,
    cod_return_rate: float = 0.0,
) -> ForecastDistribution:
    """Forecast ERRATIC series (ADI < 1.32, CV^2 >= 0.49) using Huber-loss XGBoost."""
    if len(dates) != len(series):
        raise ValueError("dates and series must have identical length")
    if len(series) < 14:
        return ewma_forecast(series, horizon_days, cod_return_rate=cod_return_rate)

    x_mat, y_target, _ = build_lag_feature_matrix(
        dates, series, external_signals, min_history_start=1
    )
    reg = XGBRegressor(
        n_estimators=70,
        max_depth=3,
        learning_rate=0.08,
        objective="reg:pseudohubererror",
        random_state=42,
        n_jobs=1,
    )
    reg.fit(x_mat, y_target)
    preds_in = np.maximum(0.0, reg.predict(x_mat))
    res_std = float(np.std(y_target - preds_in)) if len(y_target) > 1 else 0.0

    sig_map = external_signals or {}
    history = [float(v) for v in series]
    last_dt = dates[-1]
    fut_preds: list[float] = []
    for step in range(horizon_days):
        target_dt = last_dt + timedelta(days=step + 1)
        row = build_feature_row(
            target_date=target_dt,
            history_prefix=history,
            signal=sig_map.get(target_dt),
        )
        y_hat = max(0.0, float(reg.predict(np.array([row], dtype=np.float64))[0]))
        fut_preds.append(y_hat)
        history.append(y_hat)

    return build_distribution_from_point(
        point_forecast=fut_preds,
        residual_std=res_std,
        demand_category=DemandCategory.ERRATIC,
        model_name="XGBOOST_HUBER",
        confidence_score=min(0.88, 0.65 + (min(len(series), 90) / 400.0)),
        cod_return_rate=cod_return_rate,
    )


class DemandForecaster:
    """Unified Syntetos-Boylan demand router executing strictly outside LLMs (INV-01)."""

    @classmethod
    def forecast(
        cls,
        *,
        dates: list[date],
        demand_series: list[float],
        horizon_days: int = 7,
        external_signals: dict[date, ExternalFeaturePoint] | None = None,
        cod_return_rate: float = 0.0,
        use_prophet: bool = True,
        **_extra: Any,
    ) -> ForecastDistribution:
        """Classify SKU quadrant via ADI/CV^2 and route to the governed model family."""
        if not demand_series or len(dates) != len(demand_series):
            raise ValueError("dates and demand_series must be non-empty and identical length")

        category = SyntetosBoylanClassifier.classify(demand_series)
        if category == DemandCategory.SMOOTH:
            return ProphetXGBoostEnsemble.forecast(
                dates=dates,
                series=demand_series,
                horizon_days=horizon_days,
                external_signals=external_signals,
                cod_return_rate=cod_return_rate,
                use_prophet=use_prophet,
            )
        if category == DemandCategory.ERRATIC:
            return forecast_erratic_xgboost(
                dates=dates,
                series=demand_series,
                horizon_days=horizon_days,
                external_signals=external_signals,
                cod_return_rate=cod_return_rate,
            )
        return croston_sba_forecast(
            demand_series,
            horizon_days=horizon_days,
            use_sba=True,
            cod_return_rate=cod_return_rate,
            demand_category=category,
        )
