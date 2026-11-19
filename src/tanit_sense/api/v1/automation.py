"""Readiness endpoint for the governed business-alert subsystem."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/automation", tags=["Business Alerts"])


class AutomationReadinessResponse(BaseModel):
    component: Literal["business-alerts"] = "business-alerts"
    status: Literal["CONTRACT_READY"] = "CONTRACT_READY"
    durable_store_configured: bool = False
    channel_dispatch_configured: bool = False
    autonomous_purchasing_enabled: bool = False
    supported_lifecycle: list[str]
    note: str


@router.get("/status", response_model=AutomationReadinessResponse)
async def get_automation_status() -> AutomationReadinessResponse:
    """Report real readiness without fabricating workflows, events, or live metrics."""
    return AutomationReadinessResponse(
        supported_lifecycle=[
            "DETECTED",
            "QUALIFIED",
            "DELIVERED",
            "ACKNOWLEDGED",
            "SNOOZED",
            "RESOLVED",
            "EXPIRED",
        ],
        note=(
            "Alert contracts are defined; durable tenant-scoped persistence and channel "
            "adapters remain to be implemented."
        ),
    )
