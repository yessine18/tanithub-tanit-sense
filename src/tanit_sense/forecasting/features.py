"""Leak-free temporal and exogenous feature engineering (tanit-sense-forecasting-policy)."""

from __future__ import annotations

from datetime import date

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, Field

FEATURE_NAMES: tuple[str, ...] = (
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "day_of_week",
    "is_weekend",
    "is_payday_window",
    "temp_celsius",
    "precipitation_mm",
    "payday_multiplier",
    "social_trend_score",
)


class ExternalFeaturePoint(BaseModel):
    """Daily exogenous environmental and trend signals keyed by calendar date."""

    date: date
    temp_celsius: float = Field(default=20.0, ge=-10.0, le=60.0)
    precipitation_mm: float = Field(default=0.0, ge=0.0)
    payday_multiplier: float = Field(default=1.0, ge=1.0, le=1.4)
    social_trend_score: float = Field(default=0.0, ge=0.0, le=100.0)


def _lag_value(series: list[float], idx: int, lag: int) -> float:
    """Strictly look back lag >= 1 days; clamp safely to earliest available value."""
    if lag < 1:
        raise ValueError("Temporal leakage prevented: lag must be >= 1")
    pos = idx - lag
    if pos < 0:
        return 0.0 if idx == 0 else series[0]
    return float(series[pos])


def _rolling_mean_prior(series: list[float], idx: int, window: int) -> float:
    """Mean over strictly prior observations [max(0, idx - window) : idx]."""
    if idx <= 0:
        return 0.0
    start = max(0, idx - window)
    prior = series[start:idx]
    return float(np.mean(prior)) if prior else 0.0


def build_feature_row(
    *,
    target_date: date,
    history_prefix: list[float],
    signal: ExternalFeaturePoint | None = None,
) -> list[float]:
    """Construct a single leak-free feature vector strictly using values prior to target_date."""
    idx = len(history_prefix)
    # Append dummy placeholder only conceptually; _lag_value/_rolling_mean_prior never index idx
    temp_series = history_prefix
    dow = float(target_date.weekday())
    is_weekend = 1.0 if target_date.weekday() >= 5 else 0.0
    is_payday = 1.0 if (target_date.day >= 25 or target_date.day <= 5) else 0.0

    # Neutralize optional signals safely when absent (INV-04)
    temp_c = signal.temp_celsius if signal is not None else 20.0
    precip_mm = signal.precipitation_mm if signal is not None else 0.0
    payday_mult = signal.payday_multiplier if signal is not None else 1.0
    trend_score = signal.social_trend_score if signal is not None else 0.0

    return [
        _lag_value(temp_series, idx, 1),
        _lag_value(temp_series, idx, 7),
        _lag_value(temp_series, idx, 14),
        _rolling_mean_prior(temp_series, idx, 7),
        _rolling_mean_prior(temp_series, idx, 14),
        dow,
        is_weekend,
        is_payday,
        temp_c,
        precip_mm,
        payday_mult,
        trend_score,
    ]


def build_lag_feature_matrix(
    dates: list[date],
    demand_series: list[float],
    external_signals: dict[date, ExternalFeaturePoint] | None = None,
    *,
    min_history_start: int = 1,
) -> tuple[NDArray[np.float64], NDArray[np.float64], list[date]]:
    """Build (X, y, aligned_dates) ensuring target demand[t] never leaks into X[t]."""
    if len(dates) != len(demand_series):
        raise ValueError("dates and demand_series must have identical length")
    if len(dates) <= min_history_start:
        raise ValueError("Series shorter than required lag warmup window")

    sig_map = external_signals or {}
    x_rows: list[list[float]] = []
    y_vals: list[float] = []
    out_dates: list[date] = []

    for t in range(min_history_start, len(dates)):
        row = build_feature_row(
            target_date=dates[t],
            history_prefix=demand_series[:t],
            signal=sig_map.get(dates[t]),
        )
        x_rows.append(row)
        y_vals.append(float(demand_series[t]))
        out_dates.append(dates[t])

    return np.array(x_rows, dtype=np.float64), np.array(y_vals, dtype=np.float64), out_dates
