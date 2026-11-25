"""Authenticated read-only API for immutable deterministic workflow results."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status

from tanit_sense.api.auth import AuthenticatedPrincipal
from tanit_sense.api.dependencies import get_session_factory
from tanit_sense.api.v1.store_profile import get_profile_reader
from tanit_sense.core.config import settings
from tanit_sense.domain.forecast_execution import DeterministicForecastXAIResult
from tanit_sense.infrastructure.db.session import get_tenant_session
from tanit_sense.infrastructure.db.workflow_result_repository import (
    PostgresWorkflowResultRepository,
    WorkflowResultIntegrityError,
)
from tanit_sense.simulation.demo_auth import (
    demo_auth_enabled,
    demo_workflow_result_repository,
)

router = APIRouter(prefix="/workflow-results", tags=["Workflow Results"])


class WorkflowResultReader(Protocol):
    async def get(
        self,
        *,
        tenant_id: UUID,
        workflow_run_id: UUID,
    ) -> DeterministicForecastXAIResult | None: ...


async def get_workflow_result_repository(
    principal: AuthenticatedPrincipal = Depends(get_profile_reader),
) -> AsyncIterator[WorkflowResultReader]:
    if demo_auth_enabled(
        environment=settings.ENVIRONMENT,
        enabled=settings.ENABLE_DEMO_AUTH,
    ):
        yield demo_workflow_result_repository
        return
    session_factory = get_session_factory()
    async with get_tenant_session(session_factory, principal.tenant_id) as session:
        yield PostgresWorkflowResultRepository(session)


@router.get("/{workflow_run_id}", response_model=DeterministicForecastXAIResult)
async def read_workflow_result(
    workflow_run_id: UUID,
    response: Response,
    principal: AuthenticatedPrincipal = Depends(get_profile_reader),
    repository: WorkflowResultReader = Depends(get_workflow_result_repository),
) -> DeterministicForecastXAIResult:
    try:
        result = await repository.get(
            tenant_id=principal.tenant_id,
            workflow_run_id=workflow_run_id,
        )
    except WorkflowResultIntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stored workflow result failed integrity verification",
        ) from exc
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Workflow result not found"
        )
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Pragma"] = "no-cache"
    return result
