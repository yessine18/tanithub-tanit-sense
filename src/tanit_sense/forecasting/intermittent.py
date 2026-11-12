"""Croston and Syntetos-Boylan Approximation (SBA) models for intermittent/lumpy SKUs."""

from __future__ import annotations

import numpy as np

from tanit_sense.domain.taxonomy import DemandCategory, SyntetosBoylanClassifier
from tanit_sense.forecasting.baseline import ForecastDistribution, build_distribution_from_point


def croston_sba_forecast(
    series: list[float],
    horizon_days: int = 7,
    *,
    alpha: float = 0.15,
    use_sba: bool = True,
    cod_return_rate: float = 0.0,
    demand_category: DemandCategory | None = None,
) -> ForecastDistribution:
    """Forecast intermittent/lumpy series using Croston or unbiased SBA correction.

    SBA de-biases classical Croston via factor (1 - alpha / 2) * (z / p).
    """
    if not series:
        raise ValueError("series cannot be empty")
    if not (0.0 < alpha <= 1.0):
        raise ValueError("alpha must be in (0.0, 1.0]")

    cat = demand_category or SyntetosBoylanClassifier.classify(series)
    non_zeros = [float(x) for x in series if x > 0.0]
    if not non_zeros:
        return build_distribution_from_point(
            point_forecast=[0.0] * horizon_days,
            residual_std=0.0,
            demand_category=cat,
            model_name="CROSTON_SBA" if use_sba else "CROSTON",
            confidence_score=0.60 if len(series) >= 30 else 0.40,
            cod_return_rate=cod_return_rate,
        )

    # Initialize non-zero size z and inter-arrival period p from first demand event
    first_idx = next(i for i, v in enumerate(series) if v > 0.0)
    z = float(series[first_idx])
    p = float(max(1, first_idx + 1))
    periods_since = 0
    one_step_errors: list[float] = []
    bias_factor = (1.0 - alpha / 2.0) if use_sba else 1.0

    for t in range(first_idx + 1, len(series)):
        periods_since += 1
        pred_rate = bias_factor * (z / p)
        actual = float(series[t])
        one_step_errors.append(actual - pred_rate)
        if actual > 0.0:
            z = alpha * actual + (1.0 - alpha) * z
            p = alpha * float(periods_since) + (1.0 - alpha) * p
            periods_since = 0

    rate = max(0.0, bias_factor * (z / p))
    res_std = float(np.std(one_step_errors)) if one_step_errors else float(np.std(series))
    # Lumpy SKU safety/uncertainty confidence is lower than smooth steady SKUs
    base_conf = 0.68 if cat == DemandCategory.INTERMITTENT else 0.61
    if len(series) < 30:
        base_conf = min(base_conf, 0.55)

    return build_distribution_from_point(
        point_forecast=[rate] * horizon_days,
        residual_std=res_std,
        demand_category=cat,
        model_name="CROSTON_SBA" if use_sba else "CROSTON",
        confidence_score=base_conf,
        cod_return_rate=cod_return_rate,
    )
