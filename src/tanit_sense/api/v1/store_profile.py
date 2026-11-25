"""Authenticated, tenant-scoped store-profile onboarding API."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from tanit_sense.api.auth import (
    AuthenticatedPrincipal,
    get_current_principal,
    require_tanit_sense_subscription,
)
from tanit_sense.api.dependencies import get_session_factory
from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole
from tanit_sense.infrastructure.db import PostgresStoreProfileRepository
from tanit_sense.infrastructure.db.session import get_tenant_session
from tanit_sense.ingestion.contracts import (
    ManagerPreferences,
    OperationalConstraints,
    StoreLifecycleState,
    StoreProfileRecord,
)
from tanit_sense.simulation.demo_auth import (
    demo_auth_enabled,
    demo_store_profile_repository,
)

router = APIRouter(prefix="/store/profile", tags=["Store Profile"])

_PROFILE_READERS = {
    PlatformRole.TENANT_VIEWER,
    PlatformRole.TENANT_PURCHASER,
    PlatformRole.TENANT_ADMIN,
}


class StoreProfileUpsertRequest(BaseModel):
    """Editable onboarding values; identity and provenance are server-controlled."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    country_code: str = Field(min_length=2, max_length=2, pattern="^[A-Z]{2}$")
    region: str = Field(min_length=1, max_length=120)
    catchment_area: str = Field(min_length=1, max_length=200)
    store_format: str = Field(min_length=1, max_length=80)
    primary_category: str | None = Field(default=None, max_length=80)
    manager_preferences: ManagerPreferences = Field(default_factory=ManagerPreferences)
    operational_constraints: OperationalConstraints = Field(default_factory=OperationalConstraints)


class StoreProfileUpsertResponse(BaseModel):
    profile: StoreProfileRecord
    created: bool


class StoreProfileRepositoryPort(Protocol):
    async def get(self, *, tenant_id: UUID) -> StoreProfileRecord | None: ...

    async def upsert(
        self,
        *,
        tenant_id: UUID,
        actor_user_id: UUID,
        actor_role: PlatformRole,
        profile: StoreProfileRecord,
    ) -> tuple[StoreProfileRecord, bool]: ...


async def get_store_profile_repository(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> AsyncIterator[StoreProfileRepositoryPort]:
    """Use the explicit local demo adapter or an RLS-scoped production transaction."""
    if demo_auth_enabled(
        environment=settings.ENVIRONMENT,
        enabled=settings.ENABLE_DEMO_AUTH,
    ):
        yield demo_store_profile_repository
        return
    session_factory = get_session_factory()
    async with get_tenant_session(session_factory, principal.tenant_id) as session:
        yield PostgresStoreProfileRepository(session)


async def get_profile_reader(
    principal: AuthenticatedPrincipal = Depends(require_tanit_sense_subscription),
) -> AuthenticatedPrincipal:
    if principal.role not in _PROFILE_READERS:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Profile access denied")
    return principal


async def get_profile_writer(
    principal: AuthenticatedPrincipal = Depends(get_profile_reader),
) -> AuthenticatedPrincipal:
    if principal.role != PlatformRole.TENANT_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Profile update denied")
    return principal


@router.get("", response_model=StoreProfileRecord)
async def read_store_profile(
    principal: AuthenticatedPrincipal = Depends(get_profile_reader),
    repository: StoreProfileRepositoryPort = Depends(get_store_profile_repository),
) -> StoreProfileRecord:
    profile = await repository.get(tenant_id=principal.tenant_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store profile not found")
    return profile


@router.put("", response_model=StoreProfileUpsertResponse)
async def upsert_store_profile(
    request: StoreProfileUpsertRequest,
    principal: AuthenticatedPrincipal = Depends(get_profile_writer),
    repository: StoreProfileRepositoryPort = Depends(get_store_profile_repository),
) -> StoreProfileUpsertResponse:
    profile = StoreProfileRecord(
        tenant_id=principal.tenant_id,
        store_id=principal.tenant_id,
        name=request.name,
        country_code=request.country_code,
        region=request.region,
        catchment_area=request.catchment_area,
        store_format=request.store_format,
        primary_category=request.primary_category,
        lifecycle_state=StoreLifecycleState.COLD_START,
        manager_preferences=request.manager_preferences,
        operational_constraints=request.operational_constraints,
        source_system="TANITHUB_ONBOARDING_API",
        updated_at=datetime.now(UTC),
    )
    stored, created = await repository.upsert(
        tenant_id=principal.tenant_id,
        actor_user_id=principal.user_id,
        actor_role=principal.role,
        profile=profile,
    )
    return StoreProfileUpsertResponse(profile=stored, created=created)
