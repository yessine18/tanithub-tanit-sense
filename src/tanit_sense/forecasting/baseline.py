"""Baseline deterministic time-series forecasters (Naive, Seasonal Naive, EWMA)."""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, Field

from tanit_sense.domain.taxonomy import DemandCategory, SyntetosBoylanClassifier


class ForecastDistribution(BaseModel):
    """Probabilistic multi-horizon demand forecast output ($P_{10}, P_{50}, P_{90}$)."""

    horizon_days: int = Field(ge=1)
    daily_p10: list[float]
    daily_p50: list[float]
    daily_p90: list[float]
    total_p10: float = Field(ge=0.0)
    total_p50: float = Field(ge=0.0)
    total_p90: float = Field(ge=0.0)
    demand_category: DemandCategory
    model_name: str
    confidence_score: float = Field(ge=0.0, le=1.0)


def build_distribution_from_point(
    *,
    point_forecast: list[float],
    residual_std: float,
    demand_category: DemandCategory,
    model_name: str,
    confidence_score: float,
    cod_return_rate: float = 0.0,
) -> ForecastDistribution:
    """Apply COD return netting and construct calibrated non-negative P10/P50/P90 intervals."""
    if not (0.0 <= cod_return_rate < 1.0):
        raise ValueError("cod_return_rate must be in [0.0, 1.0)")

    realized_factor = 1.0 - cod_return_rate
    z_80 = 1.2816  # 10th / 90th normal quantile
    sigma = max(0.0, residual_std * realized_factor)

    p10: list[float] = []
    p50: list[float] = []
    p90: list[float] = []
    for raw_val in point_forecast:
        mid = max(0.0, float(raw_val) * realized_factor)
        low = max(0.0, mid - z_80 * sigma)
        high = max(mid, mid + z_80 * sigma)
        p10.append(round(low, 4))
        p50.append(round(mid, 4))
        p90.append(round(high, 4))

    return ForecastDistribution(
        horizon_days=len(point_forecast),
        daily_p10=p10,
        daily_p50=p50,
        daily_p90=p90,
        total_p10=round(sum(p10), 4),
        total_p50=round(sum(p50), 4),
        total_p90=round(sum(p90), 4),
        demand_category=demand_category,
        model_name=model_name,
        confidence_score=round(min(1.0, max(0.0, confidence_score)), 4),
    )


def naive_forecast(
    series: list[float],
    horizon_days: int = 7,
    *,
    cod_return_rate: float = 0.0,
) -> ForecastDistribution:
    """Last-observation carry-forward baseline."""
    if not series:
        raise ValueError("series cannot be empty")
    last_val = max(0.0, float(series[-1]))
    diffs = np.diff(series) if len(series) > 1 else np.array([0.0])
    res_std = float(np.std(diffs))
    cat = SyntetosBoylanClassifier.classify(series)
    return build_distribution_from_point(
        point_forecast=[last_val] * horizon_days,
        residual_std=res_std,
        demand_category=cat,
        model_name="NAIVE",
        confidence_score=0.55 if len(series) >= 7 else 0.40,
        cod_return_rate=cod_return_rate,
    )


def seasonal_naive_forecast(
    series: list[float],
    horizon_days: int = 7,
    *,
    season_length: int = 7,
    cod_return_rate: float = 0.0,
) -> ForecastDistribution:
    """Weekly seasonal naive benchmark repeating same weekday from prior week."""
    if not series:
        raise ValueError("series cannot be empty")
    eff_season = min(season_length, len(series))
    tail = series[-eff_season:]
    preds = [max(0.0, float(tail[h % eff_season])) for h in range(horizon_days)]
    if len(series) > eff_season:
        res = [series[i] - series[i - eff_season] for i in range(eff_season, len(series))]
        res_std = float(np.std(res))
    else:
        res_std = float(np.std(series)) if len(series) > 1 else 0.0
    cat = SyntetosBoylanClassifier.classify(series)
    return build_distribution_from_point(
        point_forecast=preds,
        residual_std=res_std,
        demand_category=cat,
        model_name="SEASONAL_NAIVE",
        confidence_score=0.65 if len(series) >= 14 else 0.45,
        cod_return_rate=cod_return_rate,
    )


def ewma_forecast(
    series: list[float],
    horizon_days: int = 7,
    *,
    alpha: float = 0.25,
    cod_return_rate: float = 0.0,
) -> ForecastDistribution:
    """Exponentially Weighted Moving Average level forecaster."""
    if not series:
        raise ValueError("series cannot be empty")
    if not (0.0 < alpha <= 1.0):
        raise ValueError("alpha must be in (0.0, 1.0]")

    level = float(series[0])
    residuals: list[float] = []
    for val in series[1:]:
        residuals.append(float(val) - level)
        level = alpha * float(val) + (1.0 - alpha) * level

    res_std = float(np.std(residuals)) if residuals else 0.0
    cat = SyntetosBoylanClassifier.classify(series)
    return build_distribution_from_point(
        point_forecast=[max(0.0, level)] * horizon_days,
        residual_std=res_std,
        demand_category=cat,
        model_name="EWMA",
        confidence_score=0.72 if len(series) >= 14 else 0.50,
        cod_return_rate=cod_return_rate,
    )
