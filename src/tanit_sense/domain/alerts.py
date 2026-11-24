"""Deterministic business-alert lifecycle, priority, and deduplication rules."""

from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from pydantic import Field

from tanit_sense.domain.contracts import (
    AlertAuditEvent,
    AlertLifecycleState,
    AlertSeverity,
    AwareDateTime,
    BusinessAlertContract,
    VersionedContract,
)


class AlertAction(StrEnum):
    QUALIFY = "QUALIFY"
    DELIVER = "DELIVER"
    ACKNOWLEDGE = "ACKNOWLEDGE"
    SNOOZE = "SNOOZE"
    RESUME = "RESUME"
    RESOLVE = "RESOLVE"
    EXPIRE = "EXPIRE"


class AlertTransitionRequest(VersionedContract):
    action: AlertAction
    occurred_at: AwareDateTime
    actor_id: UUID | None = None
    note: str = Field(default="", max_length=240)
    snoozed_until: AwareDateTime | None = None


_TRANSITIONS: dict[tuple[AlertLifecycleState, AlertAction], AlertLifecycleState] = {
    (AlertLifecycleState.DETECTED, AlertAction.QUALIFY): AlertLifecycleState.QUALIFIED,
    (AlertLifecycleState.QUALIFIED, AlertAction.DELIVER): AlertLifecycleState.DELIVERED,
    (AlertLifecycleState.DELIVERED, AlertAction.ACKNOWLEDGE): AlertLifecycleState.ACKNOWLEDGED,
    (AlertLifecycleState.DELIVERED, AlertAction.SNOOZE): AlertLifecycleState.SNOOZED,
    (AlertLifecycleState.ACKNOWLEDGED, AlertAction.SNOOZE): AlertLifecycleState.SNOOZED,
    (AlertLifecycleState.SNOOZED, AlertAction.RESUME): AlertLifecycleState.DELIVERED,
    (AlertLifecycleState.DELIVERED, AlertAction.RESOLVE): AlertLifecycleState.RESOLVED,
    (AlertLifecycleState.ACKNOWLEDGED, AlertAction.RESOLVE): AlertLifecycleState.RESOLVED,
    (AlertLifecycleState.SNOOZED, AlertAction.RESOLVE): AlertLifecycleState.RESOLVED,
}

for _state in (
    AlertLifecycleState.DETECTED,
    AlertLifecycleState.QUALIFIED,
    AlertLifecycleState.DELIVERED,
    AlertLifecycleState.ACKNOWLEDGED,
    AlertLifecycleState.SNOOZED,
):
    _TRANSITIONS[(_state, AlertAction.EXPIRE)] = AlertLifecycleState.EXPIRED


def transition_alert(
    alert: BusinessAlertContract,
    request: AlertTransitionRequest,
) -> BusinessAlertContract:
    """Apply one allowed state change and preserve an append-only audit history."""

    target = _TRANSITIONS.get((alert.lifecycle_state, request.action))
    if target is None:
        raise ValueError(
            "alert transition "
            f"{alert.lifecycle_state.value} -> {request.action.value} is not allowed"
        )

    manager_actions = {
        AlertAction.ACKNOWLEDGE,
        AlertAction.SNOOZE,
        AlertAction.RESUME,
        AlertAction.RESOLVE,
    }
    if request.action in manager_actions and request.actor_id is None:
        raise ValueError("manager alert actions require actor_id")
    if request.action == AlertAction.SNOOZE:
        if request.snoozed_until is None or request.snoozed_until <= request.occurred_at:
            raise ValueError("snooze requires a future snoozed_until")

    updates: dict[str, object] = {
        "lifecycle_state": target,
        "audit_history": [
            *alert.audit_history,
            AlertAuditEvent(
                state=target,
                occurred_at=request.occurred_at,
                actor_id=request.actor_id,
                note=request.note,
            ),
        ],
    }
    if target == AlertLifecycleState.SNOOZED:
        updates["snoozed_until"] = request.snoozed_until
    elif request.action == AlertAction.RESUME:
        updates["snoozed_until"] = None
    if target == AlertLifecycleState.RESOLVED:
        updates["resolved_at"] = request.occurred_at
        updates["snoozed_until"] = None
    return BusinessAlertContract.model_validate({**alert.model_dump(), **updates})


_SEVERITY_WEIGHT = {
    AlertSeverity.INFO: 5.0,
    AlertSeverity.LOW: 20.0,
    AlertSeverity.MEDIUM: 40.0,
    AlertSeverity.HIGH: 70.0,
    AlertSeverity.CRITICAL: 90.0,
}


def calculate_alert_priority(
    severity: AlertSeverity,
    confidence_score: float,
    *,
    actionable: bool,
) -> float:
    """Rank alerts without an LLM; non-actionable signals remain analytics-only."""

    if not 0.0 <= confidence_score <= 1.0:
        raise ValueError("confidence_score must be between 0 and 1")
    action_weight = 10.0 if actionable else -20.0
    return min(100.0, max(0.0, _SEVERITY_WEIGHT[severity] + confidence_score * 10 + action_weight))


def deduplicate_alerts(alerts: list[BusinessAlertContract]) -> list[BusinessAlertContract]:
    """Collapse same-scope duplicate keys while preserving the newest observation."""

    grouped: dict[tuple[UUID, UUID, str], BusinessAlertContract] = {}
    for alert in sorted(alerts, key=lambda item: item.last_observed_at):
        key = (alert.tenant_id, alert.store_id, alert.deduplication_key)
        existing = grouped.get(key)
        if existing is None:
            grouped[key] = alert
            continue
        grouped[key] = alert.model_copy(
            update={
                "first_observed_at": min(existing.first_observed_at, alert.first_observed_at),
                "occurrence_count": existing.occurrence_count + alert.occurrence_count,
            }
        )
    return list(grouped.values())


__all__ = [
    "AlertAction",
    "AlertTransitionRequest",
    "calculate_alert_priority",
    "deduplicate_alerts",
    "transition_alert",
]
