"""Tenant-scoped PostgreSQL repository for persistent store onboarding."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from tanit_sense.core.security import PlatformRole
from tanit_sense.infrastructure.audit import AuditLogger
from tanit_sense.infrastructure.db.models import StoreProfileModel
from tanit_sense.ingestion.contracts import (
    ManagerPreferences,
    OperationalConstraints,
    StoreLifecycleState,
    StoreProfileRecord,
)


class PostgresStoreProfileRepository:
    """Read and upsert the single v1 store profile visible to an RLS tenant."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, *, tenant_id: UUID) -> StoreProfileRecord | None:
        stmt = select(StoreProfileModel).where(
            StoreProfileModel.tenant_id == tenant_id,
            StoreProfileModel.store_id == tenant_id,
        )
        row = await self._session.scalar(stmt)
        return None if row is None else self._to_contract(row)

    async def upsert(
        self,
        *,
        tenant_id: UUID,
        actor_user_id: UUID,
        actor_role: PlatformRole,
        profile: StoreProfileRecord,
    ) -> tuple[StoreProfileRecord, bool]:
        """Create or replace profile values and append an audit record atomically."""
        if profile.tenant_id != tenant_id or profile.store_id != tenant_id:
            raise ValueError("store profile does not match the authenticated tenant")

        # Serialize same-tenant create/update requests so the unique profile row remains idempotent.
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:tenant_id, 0))"),
            {"tenant_id": str(tenant_id)},
        )
        stmt = select(StoreProfileModel).where(
            StoreProfileModel.tenant_id == tenant_id,
            StoreProfileModel.store_id == tenant_id,
        )
        row = await self._session.scalar(stmt)
        created = row is None
        if row is None:
            row = StoreProfileModel(
                id=profile.profile_id,
                tenant_id=tenant_id,
                store_id=tenant_id,
                name=profile.name,
                country_code=profile.country_code,
                region=profile.region,
                catchment_area=profile.catchment_area,
                store_format=profile.store_format,
                primary_category=profile.primary_category,
                lifecycle_state=profile.lifecycle_state.value,
                preferences_json=profile.manager_preferences.model_dump(mode="json"),
                constraints_json=profile.operational_constraints.model_dump(mode="json"),
                source_system=profile.source_system,
                updated_at=profile.updated_at,
            )
            self._session.add(row)
        else:
            row.name = profile.name
            row.country_code = profile.country_code
            row.region = profile.region
            row.catchment_area = profile.catchment_area
            row.store_format = profile.store_format
            row.primary_category = profile.primary_category
            row.preferences_json = profile.manager_preferences.model_dump(mode="json")
            row.constraints_json = profile.operational_constraints.model_dump(mode="json")
            row.source_system = profile.source_system
            row.updated_at = profile.updated_at

        await self._session.flush()
        await AuditLogger.record_event(
            self._session,
            tenant_id=tenant_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            action="STORE_PROFILE_CREATED" if created else "STORE_PROFILE_UPDATED",
            entity_type="store_profile",
            entity_id=str(row.id),
            payload={
                "store_id": str(tenant_id),
                "contract_version": profile.contract_version,
                "updated_sections": [
                    "characteristics",
                    "manager_preferences",
                    "operational_constraints",
                ],
            },
        )
        return self._to_contract(row), created

    @staticmethod
    def _to_contract(row: StoreProfileModel) -> StoreProfileRecord:
        return StoreProfileRecord(
            profile_id=row.id,
            tenant_id=row.tenant_id,
            store_id=row.store_id,
            name=row.name,
            country_code=row.country_code,
            region=row.region,
            catchment_area=row.catchment_area,
            store_format=row.store_format,
            primary_category=row.primary_category,
            lifecycle_state=StoreLifecycleState(row.lifecycle_state),
            manager_preferences=ManagerPreferences.model_validate(row.preferences_json),
            operational_constraints=OperationalConstraints.model_validate(row.constraints_json),
            source_system=row.source_system,
            updated_at=row.updated_at,
        )
