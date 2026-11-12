"""Live non-PII project progress & real B2B dataset monitoring endpoint."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends

from tanit_sense.core.config import settings
from tanit_sense.domain.project_monitor import (
    ProjectMonitoringSnapshot,
    build_project_monitoring_snapshot,
)

router = APIRouter(prefix="/monitor", tags=["Project Monitor"])

_DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[4]


def get_monitor_repo_root() -> Path:
    """Resolve repository root cleanly for project monitoring (overridable in tests)."""
    return _DEFAULT_REPO_ROOT


def get_monitor_processed_dir(
    repo_root: Path = Depends(get_monitor_repo_root),
) -> Path:
    """Resolve processed CSV directory relative to repository root."""
    configured = Path(settings.DATA_PROCESSED_DIR)
    return configured if configured.is_absolute() else (repo_root / configured)


@router.get("/overview", response_model=ProjectMonitoringSnapshot)
async def get_project_monitoring_overview(
    repo_root: Path = Depends(get_monitor_repo_root),
    processed_dir: Path = Depends(get_monitor_processed_dir),
) -> ProjectMonitoringSnapshot:
    """Return live aggregate workspace telemetry, milestone progress, and real B2B charts."""
    return build_project_monitoring_snapshot(
        repo_root=repo_root,
        processed_dir=processed_dir,
        project_name=settings.PROJECT_NAME,
        project_version=settings.VERSION,
    )
