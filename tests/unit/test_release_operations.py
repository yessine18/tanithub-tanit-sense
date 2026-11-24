from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.forecasting.evaluation_policy import (
    ForecastReleaseGateDecision,
    ReleaseGateState,
    ThresholdDirection,
)
from tanit_sense.forecasting.release_operations import (
    OwnerReleaseReview,
    OwnerReviewOutcome,
    RollbackTarget,
    RolloutMonitoringCheck,
    RolloutPolicyStatus,
    RolloutStagePlan,
    StageDecisionState,
    StagedRolloutPolicy,
    evaluate_rollout_stage,
)

TENANT_ID = UUID("11111111-1111-1111-1111-111111111111")
NOW = datetime(2026, 11, 24, 12, tzinfo=UTC)


def _gate(*, state: ReleaseGateState = ReleaseGateState.ELIGIBLE_FOR_OWNER_REVIEW):
    return ForecastReleaseGateDecision(
        tenant_id=TENANT_ID,
        policy_id=uuid4(),
        policy_version="evaluation-v1",
        evaluated_at=NOW,
        state=state,
        total_sample_count=100,
        reviewed_cohorts=["ALL"],
        reason_codes=[] if state == ReleaseGateState.ELIGIBLE_FOR_OWNER_REVIEW else ["BLOCKED"],
    )


def _policy(*, status: RolloutPolicyStatus = RolloutPolicyStatus.APPROVED):
    approval = (
        {"approved_by_user_id": uuid4(), "approved_at": NOW}
        if status == RolloutPolicyStatus.APPROVED
        else {}
    )
    return StagedRolloutPolicy(
        tenant_id=TENANT_ID,
        policy_version="rollout-v1",
        status=status,
        candidate_model_version="hybrid-v2",
        max_monitoring_age_minutes=30,
        stages=[
            RolloutStagePlan(
                stage_order=1,
                stage_name="owner-defined-first-stage",
                scope_ref="scope:approved:first",
                minimum_observation_hours=24,
                required_monitoring_checks={"forecast_quality", "service_health"},
            ),
            RolloutStagePlan(
                stage_order=2,
                stage_name="owner-defined-second-stage",
                scope_ref="scope:approved:second",
                minimum_observation_hours=48,
                required_monitoring_checks={"forecast_quality", "service_health"},
            ),
        ],
        rollback_target=RollbackTarget(
            model_version="hybrid-v1",
            deployment_ref="deployment:hybrid-v1",
            compatibility_ref="compatibility:hybrid-v2-to-v1",
            restore_procedure_ref="runbook:rollback:hybrid-v1",
        ),
        audit_retention_ref="policy:audit-retention:to-validate",
        **approval,
    )


def _review(
    gate: ForecastReleaseGateDecision,
    policy: StagedRolloutPolicy,
    *,
    outcome: OwnerReviewOutcome = OwnerReviewOutcome.APPROVED,
):
    return OwnerReleaseReview(
        tenant_id=TENANT_ID,
        release_gate_decision_id=gate.decision_id,
        rollout_policy_id=policy.rollout_policy_id,
        rollout_policy_version=policy.policy_version,
        candidate_model_version=policy.candidate_model_version,
        outcome=outcome,
        authorized_stage_order=1 if outcome == OwnerReviewOutcome.APPROVED else None,
        reviewed_by_user_id=uuid4(),
        reviewed_at=NOW,
        authentication_context_ref="auth:owner-session:verified",
        rationale="Reviewed against the approved evidence package.",
        evidence_refs=["release-gate:decision", "rollout-policy:approved"],
    )


def _check(
    name: str,
    *,
    value: float = 0.1,
    critical: bool = False,
    observed_at: datetime = NOW,
):
    return RolloutMonitoringCheck(
        tenant_id=TENANT_ID,
        candidate_model_version="hybrid-v2",
        stage_order=1,
        check_name=name,
        metric_name=f"{name}_metric",
        metric_value=value,
        threshold_value=0.2,
        threshold_direction=ThresholdDirection.MAXIMUM_ALLOWED,
        critical=critical,
        observed_at=observed_at,
        source_version="monitor-v1",
        provenance_ref=f"monitor:{name}:1",
    )


def test_owner_approval_authorizes_only_the_initial_stage() -> None:
    gate = _gate()
    policy = _policy()

    decision = evaluate_rollout_stage(
        tenant_id=TENANT_ID,
        release_gate=gate,
        owner_review=_review(gate, policy),
        policy=policy,
        current_stage_order=None,
        monitoring_checks=[],
        evaluated_at=NOW,
    )

    assert decision.state == StageDecisionState.AUTHORIZED_FOR_INITIAL_STAGE
    assert decision.next_stage_order == 1
    assert decision.owner_action_required is True
    assert decision.automatic_promotion_permitted is False
    assert decision.automated_deployment_performed is False


def test_blocked_release_gate_or_rejected_review_fails_closed() -> None:
    gate = _gate(state=ReleaseGateState.BLOCKED)
    policy = _policy()

    decision = evaluate_rollout_stage(
        tenant_id=TENANT_ID,
        release_gate=gate,
        owner_review=_review(gate, policy, outcome=OwnerReviewOutcome.REJECTED),
        policy=policy,
        current_stage_order=None,
        monitoring_checks=[],
        evaluated_at=NOW,
    )

    assert decision.state == StageDecisionState.BLOCKED
    assert "RELEASE_GATE_NOT_ELIGIBLE" in decision.reason_codes
    assert "OWNER_REVIEW_NOT_APPROVED" in decision.reason_codes


def test_passing_stage_is_only_eligible_for_another_owner_decision() -> None:
    gate = _gate()
    policy = _policy()

    decision = evaluate_rollout_stage(
        tenant_id=TENANT_ID,
        release_gate=gate,
        owner_review=_review(gate, policy),
        policy=policy,
        current_stage_order=1,
        monitoring_checks=[_check("forecast_quality"), _check("service_health")],
        evaluated_at=NOW,
    )

    assert decision.state == StageDecisionState.ELIGIBLE_FOR_OWNER_DECISION
    assert decision.next_stage_order == 2
    assert decision.automatic_promotion_permitted is False


def test_critical_monitoring_failure_requires_explicit_rollback() -> None:
    gate = _gate()
    policy = _policy()

    decision = evaluate_rollout_stage(
        tenant_id=TENANT_ID,
        release_gate=gate,
        owner_review=_review(gate, policy),
        policy=policy,
        current_stage_order=1,
        monitoring_checks=[
            _check("forecast_quality"),
            _check("service_health", value=0.5, critical=True),
        ],
        evaluated_at=NOW,
    )

    assert decision.state == StageDecisionState.ROLLBACK_REQUIRED
    assert "MONITORING_THRESHOLD_FAILED:service_health" in decision.reason_codes
    assert decision.rollback_model_version == "hybrid-v1"
    assert decision.rollback_procedure_ref == "runbook:rollback:hybrid-v1"
    assert decision.automated_deployment_performed is False


def test_missing_or_stale_monitoring_holds_promotion() -> None:
    gate = _gate()
    policy = _policy()

    decision = evaluate_rollout_stage(
        tenant_id=TENANT_ID,
        release_gate=gate,
        owner_review=_review(gate, policy),
        policy=policy,
        current_stage_order=1,
        monitoring_checks=[_check("forecast_quality", observed_at=NOW - timedelta(minutes=31))],
        evaluated_at=NOW,
    )

    assert decision.state == StageDecisionState.HOLD
    assert "STALE_MONITORING_CHECK:forecast_quality" in decision.reason_codes
    assert "MISSING_MONITORING_CHECK:service_health" in decision.reason_codes


def test_rollout_policy_and_owner_review_validate_release_boundaries() -> None:
    with pytest.raises(ValidationError, match="unique and contiguous"):
        StagedRolloutPolicy(
            **_policy().model_dump(exclude={"rollout_policy_id", "stages"}),
            stages=[
                RolloutStagePlan(
                    stage_order=2,
                    stage_name="invalid-first-stage",
                    scope_ref="scope:invalid",
                    minimum_observation_hours=1,
                    required_monitoring_checks={"service_health"},
                )
            ],
        )

    gate = _gate()
    policy = _policy()
    with pytest.raises(ValidationError, match="stage 1 only"):
        OwnerReleaseReview(
            **_review(gate, policy).model_dump(exclude={"review_id", "authorized_stage_order"}),
            authorized_stage_order=2,
        )
