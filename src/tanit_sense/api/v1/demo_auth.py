"""Development-only simulated session endpoint for the browser POC."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field

from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, create_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.simulation.demo_auth import (
    demo_auth_enabled,
    derive_demo_tenant_id,
    derive_demo_user_id,
)

router = APIRouter(prefix="/demo", tags=["Development POC"])


class DemoSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    manager_name: str = Field(min_length=1, max_length=80)
    store_reference: str = Field(min_length=1, max_length=160)


class DemoSessionResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    tenant_id: UUID
    simulated_only: bool = True


@router.post("/session", response_model=DemoSessionResponse, include_in_schema=False)
async def create_demo_session(
    request: DemoSessionRequest,
    response: Response,
) -> DemoSessionResponse:
    """Issue one short-lived admin token only in explicit local development mode."""
    if not demo_auth_enabled(
        environment=settings.ENVIRONMENT,
        enabled=settings.ENABLE_DEMO_AUTH,
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    tenant_id = derive_demo_tenant_id(request.store_reference)
    user_id = derive_demo_user_id(tenant_id=tenant_id, manager_name=request.manager_name)
    token = create_access_token(
        user_id=user_id,
        tenant_id=tenant_id,
        role=PlatformRole.TENANT_ADMIN,
        subscription_tier=SubscriptionTier.PREMIUM,
        secret_key=settings.SECRET_KEY,
        expires_in_seconds=settings.DEMO_TOKEN_TTL_SECONDS,
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return DemoSessionResponse(
        access_token=token,
        expires_in_seconds=settings.DEMO_TOKEN_TTL_SECONDS,
        tenant_id=tenant_id,
    )
