"""Owner-controlled staged rollout, monitoring, and rollback contracts."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.forecasting.evaluation_policy import (
    ForecastReleaseGateDecision,
    ReleaseGateState,
    ThresholdDirection,
)


class OwnerReviewOutcome(StrEnum):
    APPROVED = "APPROVED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"


class RolloutPolicyStatus(StrEnum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    RETIRED = "RETIRED"


class StageDecisionState(StrEnum):
    BLOCKED = "BLOCKED"
    AUTHORIZED_FOR_INITIAL_STAGE = "AUTHORIZED_FOR_INITIAL_STAGE"
    HOLD = "HOLD"
    ELIGIBLE_FOR_OWNER_DECISION = "ELIGIBLE_FOR_OWNER_DECISION"
    ROLLBACK_REQUIRED = "ROLLBACK_REQUIRED"


class RollbackTarget(VersionedContract):
    """Explicit recovery target; this contract never executes the rollback."""

    model_version: str = Field(min_length=1, max_length=120)
    deployment_ref: str = Field(min_length=1, max_length=500)
    compatibility_ref: str = Field(min_length=1, max_length=500)
    restore_procedure_ref: str = Field(min_length=1, max_length=500)


class RolloutStagePlan(VersionedContract):
    """One owner-defined stage without default percentages or store counts."""

    stage_order: int = Field(ge=1)
    stage_name: str = Field(min_length=1, max_length=120)
    scope_ref: str = Field(min_length=1, max_length=500)
    minimum_observation_hours: int = Field(ge=1)
    required_monitoring_checks: set[str] = Field(min_length=1)


class StagedRolloutPolicy(VersionedContract):
    """Approved rollout and rollback policy with no production defaults."""

    rollout_policy_id: UUID = Field(default_factory=uuid4)
    policy_version: str = Field(min_length=1, max_length=120)
    tenant_id: UUID
    status: RolloutPolicyStatus
    candidate_model_version: str = Field(min_length=1, max_length=120)
    approved_by_user_id: UUID | None = None
    approved_at: AwareDateTime | None = None
    max_monitoring_age_minutes: int = Field(ge=1)
    stages: list[RolloutStagePlan] = Field(min_length=1)
    rollback_target: RollbackTarget
    audit_retention_ref: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_policy(self) -> StagedRolloutPolicy:
        if self.status == RolloutPolicyStatus.APPROVED:
            if self.approved_by_user_id is None or self.approved_at is None:
                raise ValueError("approved rollout policy requires owner and timestamp")
        orders = [stage.stage_order for stage in self.stages]
        if sorted(orders) != list(range(1, len(self.stages) + 1)):
            raise ValueError("rollout stage_order values must be unique and contiguous from 1")
        names = [stage.stage_name for stage in self.stages]
        if len(set(names)) != len(names):
            raise ValueError("rollout stage names must be unique")
        if self.rollback_target.model_version == self.candidate_model_version:
            raise ValueError("rollback target must differ from the candidate model version")
        return self


class OwnerReleaseReview(VersionedContract):
    """Authenticated owner decision scoped to the initial rollout stage only."""

    review_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    release_gate_decision_id: UUID
    rollout_policy_id: UUID
    rollout_policy_version: str = Field(min_length=1, max_length=120)
    candidate_model_version: str = Field(min_length=1, max_length=120)
    outcome: OwnerReviewOutcome
    authorized_stage_order: int | None = Field(default=None, ge=1)
    reviewed_by_user_id: UUID
    reviewed_at: AwareDateTime
    authentication_context_ref: str = Field(min_length=1, max_length=500)
    rationale: str = Field(min_length=1, max_length=2000)
    evidence_refs: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_stage_authorization(self) -> OwnerReleaseReview:
        if self.outcome == OwnerReviewOutcome.APPROVED:
            if self.authorized_stage_order != 1:
                raise ValueError("initial owner approval may authorize stage 1 only")
        elif self.authorized_stage_order is not None:
            raise ValueError("non-approved review cannot authorize a rollout stage")
        return self


class RolloutMonitoringCheck(VersionedContract):
    """One deterministic check for a specific tenant, candidate, and stage."""

    tenant_id: UUID
    candidate_model_version: str = Field(min_length=1, max_length=120)
    stage_order: int = Field(ge=1)
    check_name: str = Field(min_length=1, max_length=120)
    metric_name: str = Field(min_length=1, max_length=120)
    metric_value: float
    threshold_value: float
    threshold_direction: ThresholdDirection
    critical: bool
    observed_at: AwareDateTime
    source_version: str = Field(min_length=1, max_length=120)
    provenance_ref: str = Field(min_length=1, max_length=500)

    def passes_threshold(self) -> bool:
        if self.threshold_direction == ThresholdDirection.MAXIMUM_ALLOWED:
            return self.metric_value <= self.threshold_value
        return self.metric_value >= self.threshold_value


class RolloutStageDecision(VersionedContract):
    """Advisory release-control result; deployment and promotion stay manual."""

    decision_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    rollout_policy_id: UUID
    rollout_policy_version: str
    candidate_model_version: str
    evaluated_at: AwareDateTime
    state: StageDecisionState
    current_stage_order: int | None
    next_stage_order: int | None
    reason_codes: list[str]
    rollback_model_version: str | None = None
    rollback_procedure_ref: str | None = None
    owner_action_required: Literal[True] = True
    automatic_promotion_permitted: Literal[False] = False
    automated_deployment_performed: Literal[False] = False


def evaluate_rollout_stage(
    *,
    tenant_id: UUID,
    release_gate: ForecastReleaseGateDecision,
    owner_review: OwnerReleaseReview,
    policy: StagedRolloutPolicy,
    current_stage_order: int | None,
    monitoring_checks: list[RolloutMonitoringCheck],
    evaluated_at: AwareDateTime,
) -> RolloutStageDecision:
    """Authorize stage 1 or evaluate a running stage without deploying anything."""

    reasons: list[str] = []
    rollback_reasons: list[str] = []

    if release_gate.state != ReleaseGateState.ELIGIBLE_FOR_OWNER_REVIEW:
        reasons.append("RELEASE_GATE_NOT_ELIGIBLE")
    if release_gate.tenant_id != tenant_id:
        reasons.append("RELEASE_GATE_TENANT_MISMATCH")
    if policy.tenant_id != tenant_id or owner_review.tenant_id != tenant_id:
        reasons.append("ROLLOUT_TENANT_MISMATCH")
    if policy.status != RolloutPolicyStatus.APPROVED:
        reasons.append("ROLLOUT_POLICY_NOT_APPROVED")
    if policy.approved_at is not None and policy.approved_at > evaluated_at:
        reasons.append("ROLLOUT_POLICY_APPROVAL_IN_FUTURE")
    if owner_review.release_gate_decision_id != release_gate.decision_id:
        reasons.append("OWNER_REVIEW_GATE_MISMATCH")
    if owner_review.rollout_policy_id != policy.rollout_policy_id:
        reasons.append("OWNER_REVIEW_POLICY_MISMATCH")
    if owner_review.rollout_policy_version != policy.policy_version:
        reasons.append("OWNER_REVIEW_POLICY_VERSION_MISMATCH")
    if owner_review.candidate_model_version != policy.candidate_model_version:
        reasons.append("OWNER_REVIEW_CANDIDATE_MISMATCH")
    if owner_review.outcome != OwnerReviewOutcome.APPROVED:
        reasons.append("OWNER_REVIEW_NOT_APPROVED")
    if owner_review.reviewed_at > evaluated_at:
        reasons.append("OWNER_REVIEW_IN_FUTURE")

    if current_stage_order is None:
        if monitoring_checks:
            reasons.append("PRE_STAGE_MONITORING_NOT_ALLOWED")
        if owner_review.authorized_stage_order != 1:
            reasons.append("INITIAL_STAGE_NOT_AUTHORIZED")
        state = (
            StageDecisionState.AUTHORIZED_FOR_INITIAL_STAGE
            if not reasons
            else StageDecisionState.BLOCKED
        )
        return RolloutStageDecision(
            tenant_id=tenant_id,
            rollout_policy_id=policy.rollout_policy_id,
            rollout_policy_version=policy.policy_version,
            candidate_model_version=policy.candidate_model_version,
            evaluated_at=evaluated_at,
            state=state,
            current_stage_order=None,
            next_stage_order=1
            if state == StageDecisionState.AUTHORIZED_FOR_INITIAL_STAGE
            else None,
            reason_codes=list(dict.fromkeys(reasons)),
        )

    stage_by_order = {stage.stage_order: stage for stage in policy.stages}
    stage = stage_by_order.get(current_stage_order)
    if stage is None:
        reasons.append("UNKNOWN_CURRENT_STAGE")
    else:
        checks_by_name = {check.check_name: check for check in monitoring_checks}
        if len(checks_by_name) != len(monitoring_checks):
            reasons.append("DUPLICATE_MONITORING_CHECK")
        for check_name in sorted(stage.required_monitoring_checks):
            check = checks_by_name.get(check_name)
            if check is None:
                reasons.append(f"MISSING_MONITORING_CHECK:{check_name}")
                continue
            if check.tenant_id != tenant_id:
                reasons.append(f"MONITORING_TENANT_MISMATCH:{check_name}")
            if check.candidate_model_version != policy.candidate_model_version:
                reasons.append(f"MONITORING_CANDIDATE_MISMATCH:{check_name}")
            if check.stage_order != current_stage_order:
                reasons.append(f"MONITORING_STAGE_MISMATCH:{check_name}")
            if check.observed_at > evaluated_at:
                reasons.append(f"FUTURE_MONITORING_CHECK:{check_name}")
            elif (evaluated_at - check.observed_at).total_seconds() > (
                policy.max_monitoring_age_minutes * 60
            ):
                reasons.append(f"STALE_MONITORING_CHECK:{check_name}")
            if not check.passes_threshold():
                failure = f"MONITORING_THRESHOLD_FAILED:{check_name}"
                if check.critical:
                    rollback_reasons.append(failure)
                else:
                    reasons.append(failure)

    reasons = list(dict.fromkeys([*reasons, *rollback_reasons]))
    if rollback_reasons:
        state = StageDecisionState.ROLLBACK_REQUIRED
    elif reasons:
        state = StageDecisionState.HOLD
    else:
        state = StageDecisionState.ELIGIBLE_FOR_OWNER_DECISION

    next_stage = current_stage_order + 1 if current_stage_order < len(policy.stages) else None
    return RolloutStageDecision(
        tenant_id=tenant_id,
        rollout_policy_id=policy.rollout_policy_id,
        rollout_policy_version=policy.policy_version,
        candidate_model_version=policy.candidate_model_version,
        evaluated_at=evaluated_at,
        state=state,
        current_stage_order=current_stage_order,
        next_stage_order=next_stage
        if state == StageDecisionState.ELIGIBLE_FOR_OWNER_DECISION
        else None,
        reason_codes=reasons,
        rollback_model_version=(
            policy.rollback_target.model_version
            if state == StageDecisionState.ROLLBACK_REQUIRED
            else None
        ),
        rollback_procedure_ref=(
            policy.rollback_target.restore_procedure_ref
            if state == StageDecisionState.ROLLBACK_REQUIRED
            else None
        ),
    )


__all__ = [
    "OwnerReleaseReview",
    "OwnerReviewOutcome",
    "RollbackTarget",
    "RolloutMonitoringCheck",
    "RolloutPolicyStatus",
    "RolloutStageDecision",
    "RolloutStagePlan",
    "StageDecisionState",
    "StagedRolloutPolicy",
    "evaluate_rollout_stage",
]
