"""Read-only authenticated store-agent context endpoint."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status

from tanit_sense.api.auth import AuthenticatedPrincipal
from tanit_sense.api.v1.store_profile import (
    StoreProfileRepositoryPort,
    get_profile_reader,
    get_store_profile_repository,
)
from tanit_sense.domain.store_agent import (
    StoreAgentContext,
    StoreAgentContextError,
    build_store_agent_context,
)

router = APIRouter(prefix="/store-agent", tags=["Store Agent"])


@router.get("/context", response_model=StoreAgentContext)
async def read_store_agent_context(
    principal: AuthenticatedPrincipal = Depends(get_profile_reader),
    repository: StoreProfileRepositoryPort = Depends(get_store_profile_repository),
) -> StoreAgentContext:
    """Load one request-scoped logical agent context from the verified tenant profile."""
    profile = await repository.get(tenant_id=principal.tenant_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store profile required before store-agent context can be built",
        )
    try:
        return build_store_agent_context(
            profile=profile,
            authenticated_tenant_id=principal.tenant_id,
            actor_user_id=principal.user_id,
            actor_role=principal.role,
            subscription_tier=principal.subscription_tier,
            built_at=datetime.now(UTC),
        )
    except StoreAgentContextError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Store-agent context boundary violation",
        ) from exc
