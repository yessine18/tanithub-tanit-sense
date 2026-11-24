from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from tanit_sense.domain.alerts import (
    AlertAction,
    AlertTransitionRequest,
    calculate_alert_priority,
    deduplicate_alerts,
    transition_alert,
)
from tanit_sense.domain.contracts import (
    AlertLifecycleState,
    AlertSeverity,
    BusinessAlertContract,
)


def _alert(*, tenant_id: UUID | None = None, observed_offset: int = 0) -> BusinessAlertContract:
    now = datetime(2026, 11, 23, 10, tzinfo=UTC) + timedelta(minutes=observed_offset)
    return BusinessAlertContract(
        tenant_id=tenant_id or uuid4(),
        store_id=UUID("00000000-0000-4000-8000-000000000101"),
        affected_entity_type="SKU",
        affected_entity_id="SIM-SKU-1",
        alert_type="FORECAST_RISK",
        severity=AlertSeverity.HIGH,
        confidence_score=0.8,
        evidence_window_start=now - timedelta(hours=1),
        evidence_window_end=now,
        source_versions={"rules": "sim-v1"},
        first_observed_at=now,
        last_observed_at=now,
        recommended_action="Review evidence",
        priority_score=88,
        lifecycle_state=AlertLifecycleState.DELIVERED,
        deduplication_key="forecast-risk-sim-sku-1",
    )


def test_manager_alert_lifecycle_preserves_audit_history() -> None:
    actor_id = uuid4()
    now = datetime(2026, 11, 23, 12, tzinfo=UTC)
    acknowledged = transition_alert(
        _alert(),
        AlertTransitionRequest(
            action=AlertAction.ACKNOWLEDGE,
            occurred_at=now,
            actor_id=actor_id,
            note="Manager opened the evidence",
        ),
    )
    snoozed = transition_alert(
        acknowledged,
        AlertTransitionRequest(
            action=AlertAction.SNOOZE,
            occurred_at=now + timedelta(minutes=1),
            actor_id=actor_id,
            snoozed_until=now + timedelta(hours=24),
        ),
    )
    resumed = transition_alert(
        snoozed,
        AlertTransitionRequest(
            action=AlertAction.RESUME,
            occurred_at=now + timedelta(hours=1),
            actor_id=actor_id,
        ),
    )
    resolved = transition_alert(
        resumed,
        AlertTransitionRequest(
            action=AlertAction.RESOLVE,
            occurred_at=now + timedelta(hours=2),
            actor_id=actor_id,
        ),
    )

    assert resolved.lifecycle_state == AlertLifecycleState.RESOLVED
    assert resolved.resolved_at == now + timedelta(hours=2)
    assert [event.state for event in resolved.audit_history] == [
        AlertLifecycleState.ACKNOWLEDGED,
        AlertLifecycleState.SNOOZED,
        AlertLifecycleState.DELIVERED,
        AlertLifecycleState.RESOLVED,
    ]


def test_invalid_alert_actions_are_rejected() -> None:
    now = datetime(2026, 11, 23, 12, tzinfo=UTC)
    with pytest.raises(ValueError, match="require actor_id"):
        transition_alert(
            _alert(),
            AlertTransitionRequest(action=AlertAction.ACKNOWLEDGE, occurred_at=now),
        )
    with pytest.raises(ValueError, match="future snoozed_until"):
        transition_alert(
            _alert(),
            AlertTransitionRequest(
                action=AlertAction.SNOOZE,
                occurred_at=now,
                actor_id=uuid4(),
                snoozed_until=now,
            ),
        )


def test_priority_and_deduplication_are_deterministic_and_tenant_scoped() -> None:
    tenant_a, tenant_b = uuid4(), uuid4()
    first = _alert(tenant_id=tenant_a)
    repeated = _alert(tenant_id=tenant_a, observed_offset=5)
    other_tenant = _alert(tenant_id=tenant_b, observed_offset=5)

    deduplicated = deduplicate_alerts([first, repeated, other_tenant])

    assert len(deduplicated) == 2
    tenant_a_alert = next(item for item in deduplicated if item.tenant_id == tenant_a)
    assert tenant_a_alert.occurrence_count == 2
    assert calculate_alert_priority(AlertSeverity.HIGH, 0.8, actionable=True) == 88
    assert calculate_alert_priority(AlertSeverity.LOW, 0.4, actionable=False) == 4
