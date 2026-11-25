"""Deterministic store-workflow entry routing tests."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.orchestration_entry import (
    StoreWorkflowEntryStatus,
    StoreWorkflowNextNode,
    StoreWorkflowRequestType,
    StoreWorkflowScope,
    StoreWorkflowTargetType,
    build_store_workflow_entry,
)
from tanit_sense.domain.store_agent import build_store_agent_context
from tanit_sense.ingestion.contracts import StoreLifecycleState, StoreProfileRecord


def _context(lifecycle: StoreLifecycleState):
    tenant_id = uuid4()
    now = datetime.now(UTC)
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Test store",
        country_code="TN",
        region="Tunis",
        catchment_area="Urban",
        store_format="FASHION",
        lifecycle_state=lifecycle,
        updated_at=now,
    )
    return build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_VIEWER,
        subscription_tier=SubscriptionTier.PREMIUM,
        built_at=now,
    )


@pytest.mark.parametrize(
    ("lifecycle", "status", "next_node"),
    [
        (
            StoreLifecycleState.ACTIVE,
            StoreWorkflowEntryStatus.READY_FOR_EVIDENCE,
            StoreWorkflowNextNode.EVIDENCE_INTAKE,
        ),
        (
            StoreLifecycleState.COLD_START,
            StoreWorkflowEntryStatus.COLD_START_EVIDENCE_REQUIRED,
            StoreWorkflowNextNode.COLD_START_EVIDENCE_ROUTING,
        ),
        (
            StoreLifecycleState.PRE_OPENING,
            StoreWorkflowEntryStatus.PRE_OPENING_EVIDENCE_REQUIRED,
            StoreWorkflowNextNode.PRE_OPENING_EVIDENCE_ROUTING,
        ),
        (
            StoreLifecycleState.INACTIVE,
            StoreWorkflowEntryStatus.BLOCKED_INACTIVE_STORE,
            StoreWorkflowNextNode.END,
        ),
    ],
)
def test_entry_routes_lifecycle_without_executing_downstream_nodes(
    lifecycle: StoreLifecycleState,
    status: StoreWorkflowEntryStatus,
    next_node: StoreWorkflowNextNode,
) -> None:
    decision = build_store_workflow_entry(
        context=_context(lifecycle),
        scope=StoreWorkflowScope(request_type=StoreWorkflowRequestType.DASHBOARD),
        created_at=datetime.now(UTC),
    )
    assert decision.entry_status == status
    assert decision.next_node == next_node
    assert decision.execution_started is False
    assert decision.quantitative_output_produced is False
    assert decision.llm_invoked is False
    assert decision.purchasing_authorized is False


def test_workflow_scope_requires_safe_target_shape() -> None:
    with pytest.raises(ValidationError, match="require target_id"):
        StoreWorkflowScope(
            request_type=StoreWorkflowRequestType.FORECAST,
            target_type=StoreWorkflowTargetType.SKU,
        )
    with pytest.raises(ValidationError, match="cannot include target_id"):
        StoreWorkflowScope(
            request_type=StoreWorkflowRequestType.DASHBOARD,
            target_type=StoreWorkflowTargetType.STORE,
            target_id="not-allowed",
        )
