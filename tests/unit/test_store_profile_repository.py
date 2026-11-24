"""Persistence, audit, and tenant checks for store-profile onboarding."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from tanit_sense.core.security import PlatformRole
from tanit_sense.infrastructure.db import AuditLogModel, PostgresStoreProfileRepository
from tanit_sense.infrastructure.db.models import StoreProfileModel
from tanit_sense.ingestion.contracts import (
    ManagerPreferences,
    OperationalConstraints,
    StoreLifecycleState,
    StoreProfileRecord,
)


class _InsertSession:
    def __init__(self, result: StoreProfileModel | None = None) -> None:
        self.added: list[object] = []
        self.flush_count = 0
        self.result = result
        self.executed: list[tuple[object, object]] = []

    async def execute(self, statement: object, params: object) -> None:
        self.executed.append((statement, params))

    async def scalar(self, statement: object) -> StoreProfileModel | None:
        assert statement is not None
        return self.result

    def add(self, item: object) -> None:
        self.added.append(item)

    async def flush(self) -> None:
        self.flush_count += 1


def _profile(tenant_id) -> StoreProfileRecord:
    return StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Zen Sfax",
        country_code="TN",
        region="Sfax",
        catchment_area="Central Sfax",
        store_format="FRANCHISE",
        primary_category="FASHION",
        lifecycle_state=StoreLifecycleState.COLD_START,
        manager_preferences=ManagerPreferences(primary_objective="AVAILABILITY"),
        operational_constraints=OperationalConstraints(
            accepted_delivery_days=[2, 5], logistics_mode="HYBRID"
        ),
        source_system="TANITHUB_ONBOARDING_API",
        updated_at=datetime(2026, 11, 24, 14, tzinfo=UTC),
    )


@pytest.mark.asyncio
async def test_repository_creates_profile_and_audit_in_same_session() -> None:
    tenant_id = uuid4()
    session = _InsertSession()
    repository = PostgresStoreProfileRepository(session)  # type: ignore[arg-type]

    stored, created = await repository.upsert(
        tenant_id=tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_ADMIN,
        profile=_profile(tenant_id),
    )

    assert created is True
    assert stored.tenant_id == tenant_id
    assert stored.manager_preferences.primary_objective == "AVAILABILITY"
    assert sum(isinstance(item, StoreProfileModel) for item in session.added) == 1
    assert sum(isinstance(item, AuditLogModel) for item in session.added) == 1
    audit = next(item for item in session.added if isinstance(item, AuditLogModel))
    assert audit.action == "STORE_PROFILE_CREATED"
    assert "local_context" not in audit.payload_json
    assert session.flush_count == 2
    assert "pg_advisory_xact_lock" in str(session.executed[0][0])
    assert session.executed[0][1] == {"tenant_id": str(tenant_id)}


@pytest.mark.asyncio
async def test_repository_rejects_profile_from_another_tenant_before_query() -> None:
    tenant_id = uuid4()
    repository = PostgresStoreProfileRepository(_InsertSession())  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="authenticated tenant"):
        await repository.upsert(
            tenant_id=uuid4(),
            actor_user_id=uuid4(),
            actor_role=PlatformRole.TENANT_ADMIN,
            profile=_profile(tenant_id),
        )


@pytest.mark.asyncio
async def test_profile_edit_preserves_system_owned_lifecycle_state() -> None:
    tenant_id = uuid4()
    existing = StoreProfileModel(
        id=uuid4(),
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Existing",
        country_code="TN",
        region="Tunis",
        catchment_area="Tunis",
        store_format="URBAN",
        primary_category=None,
        lifecycle_state=StoreLifecycleState.ACTIVE.value,
        preferences_json=ManagerPreferences().model_dump(mode="json"),
        constraints_json=OperationalConstraints().model_dump(mode="json"),
        source_system="TANITHUB_ONBOARDING_API",
        updated_at=datetime(2026, 11, 23, 10, tzinfo=UTC),
    )
    session = _InsertSession(existing)
    repository = PostgresStoreProfileRepository(session)  # type: ignore[arg-type]

    stored, created = await repository.upsert(
        tenant_id=tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_ADMIN,
        profile=_profile(tenant_id),
    )

    assert created is False
    assert stored.lifecycle_state == StoreLifecycleState.ACTIVE
    audit = next(item for item in session.added if isinstance(item, AuditLogModel))
    assert audit.action == "STORE_PROFILE_UPDATED"
