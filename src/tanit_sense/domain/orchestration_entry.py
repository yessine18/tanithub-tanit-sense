"""Deterministic entry routing before evidence, forecasting, or LLM execution."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.domain.store_agent import StoreAgentContext
from tanit_sense.ingestion.contracts import StoreLifecycleState


class StoreWorkflowRequestType(StrEnum):
    DASHBOARD = "DASHBOARD"
    FORECAST = "FORECAST"
    EXPLANATION = "EXPLANATION"
    ALERT_CHECK = "ALERT_CHECK"
    CART_REVIEW = "CART_REVIEW"


class StoreWorkflowTargetType(StrEnum):
    STORE = "STORE"
    SKU = "SKU"
    CATEGORY = "CATEGORY"


class StoreWorkflowEntryStatus(StrEnum):
    READY_FOR_EVIDENCE = "READY_FOR_EVIDENCE"
    COLD_START_EVIDENCE_REQUIRED = "COLD_START_EVIDENCE_REQUIRED"
    PRE_OPENING_EVIDENCE_REQUIRED = "PRE_OPENING_EVIDENCE_REQUIRED"
    BLOCKED_INACTIVE_STORE = "BLOCKED_INACTIVE_STORE"


class StoreWorkflowNextNode(StrEnum):
    EVIDENCE_INTAKE = "EVIDENCE_INTAKE"
    COLD_START_EVIDENCE_ROUTING = "COLD_START_EVIDENCE_ROUTING"
    PRE_OPENING_EVIDENCE_ROUTING = "PRE_OPENING_EVIDENCE_ROUTING"
    END = "END"


class StoreWorkflowScope(VersionedContract):
    request_type: StoreWorkflowRequestType
    target_type: StoreWorkflowTargetType = StoreWorkflowTargetType.STORE
    target_id: str | None = Field(default=None, min_length=1, max_length=80)
    horizon_days: int | None = Field(default=None, ge=1, le=365)

    @model_validator(mode="after")
    def validate_target(self) -> StoreWorkflowScope:
        if self.target_type == StoreWorkflowTargetType.STORE and self.target_id is not None:
            raise ValueError("STORE target cannot include target_id")
        if self.target_type != StoreWorkflowTargetType.STORE and self.target_id is None:
            raise ValueError("SKU and CATEGORY targets require target_id")
        return self


class StoreWorkflowEntryDecision(VersionedContract):
    workflow_run_id: UUID = Field(default_factory=uuid4)
    trace_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    agent_instance_id: UUID
    agent_template_version: str = Field(min_length=1, max_length=80)
    scope: StoreWorkflowScope
    entry_status: StoreWorkflowEntryStatus
    next_node: StoreWorkflowNextNode
    profile_source_system: str = Field(min_length=1, max_length=80)
    profile_updated_at: AwareDateTime
    created_at: AwareDateTime
    execution_started: Literal[False] = False
    quantitative_output_produced: Literal[False] = False
    llm_invoked: Literal[False] = False
    purchasing_authorized: Literal[False] = False
    limitations: list[str] = Field(default_factory=list, max_length=10)


def build_store_workflow_entry(
    *,
    context: StoreAgentContext,
    scope: StoreWorkflowScope,
    created_at: datetime,
) -> StoreWorkflowEntryDecision:
    """Route by governed lifecycle only; downstream execution remains a separate step."""
    mapping = {
        StoreLifecycleState.ACTIVE: (
            StoreWorkflowEntryStatus.READY_FOR_EVIDENCE,
            StoreWorkflowNextNode.EVIDENCE_INTAKE,
            ["Evidence contracts must pass before deterministic forecasting can execute."],
        ),
        StoreLifecycleState.COLD_START: (
            StoreWorkflowEntryStatus.COLD_START_EVIDENCE_REQUIRED,
            StoreWorkflowNextNode.COLD_START_EVIDENCE_ROUTING,
            ["Cold-start uncertainty must remain visible throughout the workflow."],
        ),
        StoreLifecycleState.PRE_OPENING: (
            StoreWorkflowEntryStatus.PRE_OPENING_EVIDENCE_REQUIRED,
            StoreWorkflowNextNode.PRE_OPENING_EVIDENCE_ROUTING,
            ["Pre-opening context cannot be represented as observed demand."],
        ),
        StoreLifecycleState.INACTIVE: (
            StoreWorkflowEntryStatus.BLOCKED_INACTIVE_STORE,
            StoreWorkflowNextNode.END,
            ["Inactive stores cannot start a decision workflow."],
        ),
    }
    entry_status, next_node, limitations = mapping[context.lifecycle_state]
    return StoreWorkflowEntryDecision(
        tenant_id=context.tenant_id,
        store_id=context.store_id,
        agent_instance_id=context.agent_instance_id,
        agent_template_version=context.agent_template_version,
        scope=scope,
        entry_status=entry_status,
        next_node=next_node,
        profile_source_system=context.profile_source_system,
        profile_updated_at=context.profile_updated_at,
        created_at=created_at,
        limitations=limitations,
    )


__all__ = [
    "StoreWorkflowEntryDecision",
    "StoreWorkflowEntryStatus",
    "StoreWorkflowNextNode",
    "StoreWorkflowRequestType",
    "StoreWorkflowScope",
    "StoreWorkflowTargetType",
    "build_store_workflow_entry",
]
