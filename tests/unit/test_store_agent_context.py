"""Deterministic per-store agent context tests."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.store_agent import (
    CrossStoreContextPolicy,
    StoreAgentContextError,
    StoreAgentRoutingState,
    build_store_agent_context,
)
from tanit_sense.ingestion.contracts import StoreLifecycleState, StoreProfileRecord


def _profile(tenant_id=None) -> StoreProfileRecord:
    tenant_id = tenant_id or uuid4()
    return StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Barsha Lac 2",
        country_code="TN",
        region="Tunis",
        catchment_area="Lac 2",
        store_format="URBAN_FASHION",
        lifecycle_state=StoreLifecycleState.COLD_START,
        source_system="TANITHUB_ONBOARDING_API",
        updated_at=datetime.now(UTC),
    )


def test_context_is_stable_store_scoped_and_honest_about_cold_start() -> None:
    profile = _profile()
    first = build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=profile.tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_VIEWER,
        subscription_tier=SubscriptionTier.PREMIUM,
        built_at=datetime.now(UTC),
    )
    second = build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=profile.tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_ADMIN,
        subscription_tier=SubscriptionTier.PREMIUM_TANITHUB,
        built_at=datetime.now(UTC),
    )

    assert first.agent_instance_id == second.agent_instance_id
    assert first.routing_state == StoreAgentRoutingState.COLD_START_PROFILE
    assert first.preferences_are_demand_evidence is False
    assert first.cross_store_context_policy == CrossStoreContextPolicy.DISABLED_PENDING_APPROVAL


def test_context_rejects_cross_tenant_or_cross_store_profile() -> None:
    profile = _profile()
    with pytest.raises(StoreAgentContextError, match="profile tenant"):
        build_store_agent_context(
            profile=profile,
            authenticated_tenant_id=uuid4(),
            actor_user_id=uuid4(),
            actor_role=PlatformRole.TENANT_VIEWER,
            subscription_tier=SubscriptionTier.PREMIUM,
            built_at=datetime.now(UTC),
        )

    foreign_store_profile = profile.model_copy(update={"store_id": uuid4()})
    with pytest.raises(StoreAgentContextError, match="v1 store"):
        build_store_agent_context(
            profile=foreign_store_profile,
            authenticated_tenant_id=profile.tenant_id,
            actor_user_id=uuid4(),
            actor_role=PlatformRole.TENANT_VIEWER,
            subscription_tier=SubscriptionTier.PREMIUM,
            built_at=datetime.now(UTC),
        )
