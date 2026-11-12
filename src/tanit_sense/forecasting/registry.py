"""MLflow model versioning and backtest telemetry registry adapter."""

from __future__ import annotations

import logging

import mlflow
from pydantic import BaseModel

from tanit_sense.domain.taxonomy import DemandCategory
from tanit_sense.forecasting.backtest import BacktestReport

logger = logging.getLogger(__name__)


class ModelArtifactMetadata(BaseModel):
    """Metadata summary returned after logging a forecasting backtest run."""

    model_name: str
    model_version: str
    demand_category: DemandCategory
    wmape_pct: float
    bias_pct: float
    rmse: float
    run_id: str | None = None
    logged_to_mlflow: bool = False


class ModelRegistry:
    """Tracks model hyperparameters, evaluation SLA metrics, and versions via MLflow."""

    def __init__(self, tracking_uri: str, experiment_name: str = "tanit-sense-forecasting") -> None:
        self._tracking_uri = tracking_uri
        self._experiment_name = experiment_name

    def log_backtest_run(
        self,
        *,
        model_name: str,
        model_version: str,
        demand_category: DemandCategory,
        report: BacktestReport,
        params: dict[str, object] | None = None,
    ) -> ModelArtifactMetadata:
        """Record metrics safely; degrade gracefully if tracking server is unreachable."""
        run_id: str | None = None
        logged = False
        try:
            mlflow.set_tracking_uri(self._tracking_uri)
            mlflow.set_experiment(self._experiment_name)
            with mlflow.start_run(run_name=f"{model_name}-{model_version}") as run:
                mlflow.set_tag("demand_category", demand_category.value)
                mlflow.set_tag("model_version", model_version)
                if params:
                    mlflow.log_params(params)
                mlflow.log_metrics(
                    {
                        "wmape_pct": report.wmape_pct,
                        "bias_pct": report.bias_pct,
                        "rmse": report.rmse,
                        "tolerance_coverage_pct": report.tolerance_coverage_pct,
                        "folds_evaluated": float(report.folds_evaluated),
                    }
                )
                run_id = run.info.run_id
                logged = True
        except Exception as exc:
            logger.warning("MLflow tracking unavailable (%s); continuing offline.", exc)

        return ModelArtifactMetadata(
            model_name=model_name,
            model_version=model_version,
            demand_category=demand_category,
            wmape_pct=report.wmape_pct,
            bias_pct=report.bias_pct,
            rmse=report.rmse,
            run_id=run_id,
            logged_to_mlflow=logged,
        )
