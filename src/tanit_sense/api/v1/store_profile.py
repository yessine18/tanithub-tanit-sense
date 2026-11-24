"""Authenticated, tenant-scoped store-profile onboarding API."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from tanit_sense.api.auth import AuthenticatedPrincipal, require_tanit_sense_subscription
from tanit_sense.api.dependencies import get_tenant_db_session
from tanit_sense.core.security import PlatformRole
from tanit_sense.infrastructure.db import PostgresStoreProfileRepository
from tanit_sense.ingestion.contracts import (
    ManagerPreferences,
    OperationalConstraints,
    StoreLifecycleState,
    StoreProfileRecord,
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


def get_store_profile_repository(
    session: AsyncSession = Depends(get_tenant_db_session),
) -> StoreProfileRepositoryPort:
    return PostgresStoreProfileRepository(session)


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
