"""Development-only simulated identity and profile persistence adapters."""

from __future__ import annotations

import asyncio
from uuid import NAMESPACE_URL, UUID, uuid5

from tanit_sense.core.security import PlatformRole
from tanit_sense.ingestion.contracts import StoreProfileRecord

_DEMO_NAMESPACE = uuid5(NAMESPACE_URL, "https://tanithub.com/tanit-sense/demo-auth/v1")


def demo_auth_enabled(*, environment: str, enabled: bool) -> bool:
    """Fail closed outside explicit local development mode."""
    return enabled and environment.strip().lower() == "development"


def derive_demo_tenant_id(store_reference: str) -> UUID:
    """Derive a stable opaque demo tenant without trusting a client UUID."""
    normalized = store_reference.strip().casefold()
    if not normalized or len(normalized) > 160:
        raise ValueError("store_reference must contain 1 to 160 characters")
    return uuid5(_DEMO_NAMESPACE, f"store:{normalized}")


def derive_demo_user_id(*, tenant_id: UUID, manager_name: str) -> UUID:
    normalized = manager_name.strip().casefold()
    if not normalized or len(normalized) > 80:
        raise ValueError("manager_name must contain 1 to 80 characters")
    return uuid5(_DEMO_NAMESPACE, f"user:{tenant_id}:{normalized}")


class InMemoryDemoStoreProfileRepository:
    """Coroutine-safe POC repository; never selected outside local development."""

    def __init__(self) -> None:
        self._profiles: dict[UUID, StoreProfileRecord] = {}
        self._lock = asyncio.Lock()

    async def get(self, *, tenant_id: UUID) -> StoreProfileRecord | None:
        async with self._lock:
            return self._profiles.get(tenant_id)

    async def upsert(
        self,
        *,
        tenant_id: UUID,
        actor_user_id: UUID,
        actor_role: PlatformRole,
        profile: StoreProfileRecord,
    ) -> tuple[StoreProfileRecord, bool]:
        if actor_role != PlatformRole.TENANT_ADMIN:
            raise ValueError("demo profile writes require TENANT_ADMIN")
        if profile.tenant_id != tenant_id or profile.store_id != tenant_id:
            raise ValueError("demo profile does not match the authenticated tenant")
        if actor_user_id.int == 0:
            raise ValueError("demo actor identity is required")
        async with self._lock:
            current = self._profiles.get(tenant_id)
            created = current is None
            if current is not None:
                profile = profile.model_copy(
                    update={
                        "profile_id": current.profile_id,
                        "lifecycle_state": current.lifecycle_state,
                    }
                )
            self._profiles[tenant_id] = profile
            return profile, created

    async def reset(self) -> None:
        async with self._lock:
            self._profiles.clear()


demo_store_profile_repository = InMemoryDemoStoreProfileRepository()


__all__ = [
    "InMemoryDemoStoreProfileRepository",
    "demo_auth_enabled",
    "demo_store_profile_repository",
    "derive_demo_tenant_id",
    "derive_demo_user_id",
]
