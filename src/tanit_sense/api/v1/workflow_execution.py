"""Rate-limited authenticated entry point for deterministic workflow execution."""

from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Response, status

from tanit_sense.api.auth import AuthenticatedPrincipal
from tanit_sense.api.dependencies import get_session_factory, get_workflow_rate_limiter
from tanit_sense.api.v1.store_agent import get_store_agent_context
from tanit_sense.api.v1.store_profile import get_profile_reader
from tanit_sense.application.workflow_execution import (
    UnavailableWorkflowInputProvider,
    WorkflowExecutionCoordinator,
    WorkflowExecutionUnavailable,
    WorkflowInputProvider,
    WorkflowResultRepositoryPort,
)
from tanit_sense.core.config import settings
from tanit_sense.domain.forecast_execution import DeterministicForecastXAIResult
from tanit_sense.domain.orchestration_entry import StoreWorkflowScope
from tanit_sense.domain.store_agent import StoreAgentContext
from tanit_sense.infrastructure.db.session import get_tenant_session
from tanit_sense.infrastructure.db.workflow_result_repository import (
    PostgresWorkflowResultRepository,
)
from tanit_sense.infrastructure.rate_limit import WorkflowRateLimiter
from tanit_sense.simulation.demo_auth import (
    demo_auth_enabled,
    demo_workflow_result_repository,
)
from tanit_sense.simulation.poc_workflow_inputs import LocalPOCWorkflowInputProvider

router = APIRouter(prefix="/workflow-executions", tags=["Workflow Execution"])


@lru_cache(maxsize=1)
def get_workflow_execution_coordinator() -> WorkflowExecutionCoordinator:
    return WorkflowExecutionCoordinator()


@lru_cache(maxsize=1)
def get_workflow_input_provider() -> WorkflowInputProvider:
    """Use explicit local fixtures only in development; deployed environments stay closed."""
    if settings.ENVIRONMENT.strip().lower() == "development":
        return LocalPOCWorkflowInputProvider(
            environment=settings.ENVIRONMENT,
            enabled=settings.ENABLE_POC_WORKFLOW_INPUTS,
            enable_platform_forecast=settings.ENABLE_POC_PLATFORM_FORECAST,
            enable_external_market_evidence=(settings.ENABLE_POC_EXTERNAL_MARKET_EVIDENCE),
        )
    return UnavailableWorkflowInputProvider()


async def get_workflow_result_writer(
    principal: AuthenticatedPrincipal = Depends(get_profile_reader),
) -> AsyncIterator[WorkflowResultRepositoryPort]:
    if demo_auth_enabled(
        environment=settings.ENVIRONMENT,
        enabled=settings.ENABLE_DEMO_AUTH,
    ):
        yield demo_workflow_result_repository
        return
    session_factory = get_session_factory()
    async with get_tenant_session(session_factory, principal.tenant_id) as session:
        yield PostgresWorkflowResultRepository(session)


@router.post("", response_model=DeterministicForecastXAIResult)
async def execute_workflow(
    scope: StoreWorkflowScope,
    response: Response,
    principal: AuthenticatedPrincipal = Depends(get_profile_reader),
    context: StoreAgentContext = Depends(get_store_agent_context),
    rate_limiter: WorkflowRateLimiter = Depends(get_workflow_rate_limiter),
    input_provider: WorkflowInputProvider = Depends(get_workflow_input_provider),
    result_repository: WorkflowResultRepositoryPort = Depends(get_workflow_result_writer),
    coordinator: WorkflowExecutionCoordinator = Depends(get_workflow_execution_coordinator),
) -> DeterministicForecastXAIResult:
    if (
        context.tenant_id,
        context.actor_user_id,
        context.actor_role,
        context.subscription_tier,
    ) != (
        principal.tenant_id,
        principal.user_id,
        principal.role,
        principal.subscription_tier,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Store-agent context does not match authenticated principal",
        )

    try:
        rate = await rate_limiter.check(
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Durable workflow rate limiting is unavailable",
        ) from exc

    response.headers["X-RateLimit-Limit"] = str(rate.limit)
    response.headers["X-RateLimit-Remaining"] = str(rate.remaining)
    if not rate.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Workflow execution rate limit exceeded",
            headers={
                "Retry-After": str(rate.retry_after_seconds),
                "X-RateLimit-Limit": str(rate.limit),
                "X-RateLimit-Remaining": "0",
            },
        )

    try:
        result, created = await coordinator.execute(
            context=context,
            scope=scope,
            input_provider=input_provider,
            result_repository=result_repository,
        )
    except WorkflowExecutionUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Workflow-Result-Created"] = str(created).lower()
    return result
