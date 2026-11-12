"""FastAPI endpoints surfacing real B2B catalog health and store order diagnostics."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status

from tanit_sense.api.auth import AuthenticatedPrincipal, require_tanit_sense_subscription
from tanit_sense.core.config import settings
from tanit_sense.domain.b2b_diagnostics import (
    B2BOperationsReport,
    CatalogHealthReport,
    build_b2b_operations_report,
    build_catalog_health_report,
)

router = APIRouter(prefix="/b2b", tags=["B2B Diagnostics"])


def get_processed_data_dir() -> Path:
    """Resolve processed B2B CSV directory (overridable in FastAPI tests)."""
    return Path(settings.DATA_PROCESSED_DIR)


@router.get("/catalog/health", response_model=CatalogHealthReport)
async def get_catalog_health(
    _principal: AuthenticatedPrincipal = Depends(require_tanit_sense_subscription),
    processed_dir: Path = Depends(get_processed_data_dir),
) -> CatalogHealthReport:
    """Return real catalog pricing margins, stock availability, and defect breakdown."""
    try:
        return build_catalog_health_report(processed_dir)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get("/orders/analytics", response_model=B2BOperationsReport)
async def get_b2b_orders_analytics(
    _principal: AuthenticatedPrincipal = Depends(require_tanit_sense_subscription),
    processed_dir: Path = Depends(get_processed_data_dir),
) -> B2BOperationsReport:
    """Return clean B2B store order workflows, stock-split holds, and top SKU volume."""
    try:
        return build_b2b_operations_report(processed_dir)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
