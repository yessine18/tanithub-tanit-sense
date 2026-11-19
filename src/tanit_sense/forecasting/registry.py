"""MLflow telemetry for comparing BI baselines with platform hybrid results."""

from __future__ import annotations

import logging

import mlflow
from pydantic import BaseModel

from tanit_sense.forecasting.backtest import BacktestReport

logger = logging.getLogger(__name__)


class ModelArtifactMetadata(BaseModel):
    model_name: str
    model_version: str
    cohort: str
    series_name: str
    wmape_pct: float
    bias_pct: float
    rmse: float
    run_id: str | None = None
    logged_to_mlflow: bool = False


class ModelRegistry:
    """Record evaluation telemetry without assuming a particular forecasting algorithm."""

    def __init__(self, tracking_uri: str, experiment_name: str = "tanit-sense-hybrid") -> None:
        self._tracking_uri = tracking_uri
        self._experiment_name = experiment_name

    def log_backtest_run(
        self,
        *,
        model_name: str,
        model_version: str,
        cohort: str,
        report: BacktestReport,
        params: dict[str, object] | None = None,
    ) -> ModelArtifactMetadata:
        run_id: str | None = None
        logged = False
        try:
            mlflow.set_tracking_uri(self._tracking_uri)
            mlflow.set_experiment(self._experiment_name)
            with mlflow.start_run(run_name=f"{model_name}-{model_version}") as run:
                mlflow.set_tags(
                    {
                        "cohort": cohort,
                        "model_version": model_version,
                        "series_name": report.series_name,
                    }
                )
                if params:
                    mlflow.log_params(params)
                mlflow.log_metrics(
                    {
                        "wmape_pct": report.wmape_pct,
                        "bias_pct": report.bias_pct,
                        "rmse": report.rmse,
                        "tolerance_coverage_pct": report.tolerance_coverage_pct,
                    }
                )
                run_id = run.info.run_id
                logged = True
        except Exception as exc:
            logger.warning("MLflow tracking unavailable (%s); continuing offline.", exc)
        return ModelArtifactMetadata(
            model_name=model_name,
            model_version=model_version,
            cohort=cohort,
            series_name=report.series_name,
            wmape_pct=report.wmape_pct,
            bias_pct=report.bias_pct,
            rmse=report.rmse,
            run_id=run_id,
            logged_to_mlflow=logged,
        )
