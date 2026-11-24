"""Model-agnostic evaluation for BI baselines and deterministic hybrid results."""

from __future__ import annotations

from typing import Literal

import numpy as np
from pydantic import BaseModel


class BacktestReport(BaseModel):
    series_name: str
    total_points_evaluated: int
    wmape_pct: float
    bias_pct: float
    rmse: float
    tolerance_coverage_pct: float
    outcome_labels_available: Literal[True] = True
    synthetic_only: Literal[False] = False
    accuracy_claims_permitted: Literal[True] = True


def compute_accuracy_metrics(
    actuals: list[float], predictions: list[float]
) -> tuple[float, float, float, float]:
    """Compute WMAPE, bias, RMSE, and ±10%/one-unit tolerance coverage."""
    if not actuals or len(actuals) != len(predictions):
        raise ValueError("actuals and predictions must be non-empty with equal length")
    act = np.asarray(actuals, dtype=float)
    pred = np.asarray(predictions, dtype=float)
    errors = pred - act
    denominator = float(np.sum(np.abs(act)))
    wmape = 0.0 if denominator == 0.0 else float(np.sum(np.abs(errors))) / denominator * 100
    bias = 0.0 if denominator == 0.0 else float(np.sum(errors)) / denominator * 100
    rmse = float(np.sqrt(np.mean(errors**2)))
    within_tolerance = np.abs(errors) <= np.maximum(1.0, 0.10 * np.abs(act))
    coverage = float(np.mean(within_tolerance) * 100.0)
    return round(wmape, 3), round(bias, 3), round(rmse, 4), round(coverage, 2)


def evaluate_prediction_series(
    *,
    series_name: str,
    actuals: list[float],
    predictions: list[float],
    outcome_labels_available: bool = False,
    synthetic_only: bool = False,
) -> BacktestReport:
    """Evaluate only governed real outcomes; readiness proxies cover unlabeled simulations."""

    if not outcome_labels_available:
        raise ValueError("forecast accuracy metrics require governed outcome labels")
    if synthetic_only:
        raise ValueError("synthetic data cannot support forecast accuracy claims")
    wmape, bias, rmse, coverage = compute_accuracy_metrics(actuals, predictions)
    return BacktestReport(
        series_name=series_name,
        total_points_evaluated=len(actuals),
        wmape_pct=wmape,
        bias_pct=bias,
        rmse=rmse,
        tolerance_coverage_pct=coverage,
    )
