"""Deterministic tenant-scoped context for the logical per-store decision agent."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import Field

from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.ingestion.contracts import (
    ManagerPreferences,
    OperationalConstraints,
    StoreLifecycleState,
    StoreProfileRecord,
)

_AGENT_NAMESPACE = uuid5(NAMESPACE_URL, "https://tanithub.com/tanit-sense/store-agent/v1")
_TEMPLATE_VERSION: Literal["store-decision-agent-v1"] = "store-decision-agent-v1"


class StoreAgentRoutingState(StrEnum):
    """Explicit profile-driven entry state; it does not claim forecast readiness."""

    ACTIVE_PROFILE = "ACTIVE_PROFILE"
    COLD_START_PROFILE = "COLD_START_PROFILE"
    PRE_OPENING_PROFILE = "PRE_OPENING_PROFILE"
    INACTIVE_PROFILE = "INACTIVE_PROFILE"


class CrossStoreContextPolicy(StrEnum):
    """Cross-tenant peer context remains closed until its governance is approved."""

    DISABLED_PENDING_APPROVAL = "DISABLED_PENDING_APPROVAL"


class StoreAgentContextError(ValueError):
    """Raised when verified identity and the loaded profile do not share one boundary."""


class StoreAgentContext(VersionedContract):
    """Reusable context loaded for one request; not permanent LLM memory."""

    agent_instance_id: UUID
    agent_template_version: Literal["store-decision-agent-v1"] = _TEMPLATE_VERSION
    tenant_id: UUID
    store_id: UUID
    actor_user_id: UUID
    actor_role: PlatformRole
    subscription_tier: SubscriptionTier
    profile_id: UUID
    profile_updated_at: AwareDateTime
    profile_source_system: str = Field(min_length=1, max_length=80)
    store_name: str = Field(min_length=1, max_length=200)
    country_code: str = Field(min_length=2, max_length=2)
    region: str = Field(min_length=1, max_length=120)
    catchment_area: str = Field(min_length=1, max_length=200)
    store_format: str = Field(min_length=1, max_length=80)
    primary_category: str | None = Field(default=None, max_length=80)
    lifecycle_state: StoreLifecycleState
    routing_state: StoreAgentRoutingState
    manager_preferences: ManagerPreferences
    operational_constraints: OperationalConstraints
    preferences_are_demand_evidence: Literal[False] = False
    cross_store_context_policy: CrossStoreContextPolicy = (
        CrossStoreContextPolicy.DISABLED_PENDING_APPROVAL
    )
    built_at: AwareDateTime


def _routing_state(lifecycle: StoreLifecycleState) -> StoreAgentRoutingState:
    return {
        StoreLifecycleState.ACTIVE: StoreAgentRoutingState.ACTIVE_PROFILE,
        StoreLifecycleState.COLD_START: StoreAgentRoutingState.COLD_START_PROFILE,
        StoreLifecycleState.PRE_OPENING: StoreAgentRoutingState.PRE_OPENING_PROFILE,
        StoreLifecycleState.INACTIVE: StoreAgentRoutingState.INACTIVE_PROFILE,
    }[lifecycle]


def build_store_agent_context(
    *,
    profile: StoreProfileRecord,
    authenticated_tenant_id: UUID,
    actor_user_id: UUID,
    actor_role: PlatformRole,
    subscription_tier: SubscriptionTier,
    built_at: datetime,
) -> StoreAgentContext:
    """Bind verified identity to one v1 store profile and fail closed on mismatch."""
    if profile.tenant_id != authenticated_tenant_id:
        raise StoreAgentContextError("profile tenant does not match authenticated tenant")
    if profile.store_id != authenticated_tenant_id:
        raise StoreAgentContextError("v1 store does not match authenticated tenant")

    agent_instance_id = uuid5(
        _AGENT_NAMESPACE,
        f"{profile.tenant_id}:{profile.store_id}:{_TEMPLATE_VERSION}",
    )
    return StoreAgentContext(
        agent_instance_id=agent_instance_id,
        tenant_id=profile.tenant_id,
        store_id=profile.store_id,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        subscription_tier=subscription_tier,
        profile_id=profile.profile_id,
        profile_updated_at=profile.updated_at,
        profile_source_system=profile.source_system,
        store_name=profile.name,
        country_code=profile.country_code,
        region=profile.region,
        catchment_area=profile.catchment_area,
        store_format=profile.store_format,
        primary_category=profile.primary_category,
        lifecycle_state=profile.lifecycle_state,
        routing_state=_routing_state(profile.lifecycle_state),
        manager_preferences=profile.manager_preferences,
        operational_constraints=profile.operational_constraints,
        built_at=built_at,
    )


__all__ = [
    "CrossStoreContextPolicy",
    "StoreAgentContext",
    "StoreAgentContextError",
    "StoreAgentRoutingState",
    "build_store_agent_context",
]
