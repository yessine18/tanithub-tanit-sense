from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from tanit_sense.simulation.feedback import (
    UXAcceptanceStatus,
    UXScenarioFeedbackRecord,
    UXScenarioResult,
    summarize_ux_acceptance,
)


def _record(
    scenario_id: str,
    *,
    passed: bool = True,
    submitted_at: datetime | None = None,
) -> UXScenarioFeedbackRecord:
    return UXScenarioFeedbackRecord(
        scenario_id=scenario_id,
        state_understood=passed,
        source_understood=True,
        allowed_action_understood=True,
        explanation_helpfulness=4,
        ease_of_review=4,
        submitted_at=submitted_at or datetime(2026, 11, 23, 12, tzinfo=UTC),
    )


def test_feedback_is_bounded_and_result_is_deterministic() -> None:
    record = _record("normal-hybrid-ready")

    assert record.result == UXScenarioResult.PASS
    assert record.synthetic_context is True
    assert record.can_be_used_as_demand_evidence is False
    assert record.authorizes_purchase is False

    invalid = record.model_dump()
    invalid["explanation_helpfulness"] = 6
    with pytest.raises(ValidationError, match="less than or equal to 5"):
        UXScenarioFeedbackRecord.model_validate(invalid)


def test_acceptance_requires_all_scenarios_and_uses_latest_feedback() -> None:
    required = {"ready", "stale"}
    now = datetime(2026, 11, 23, 12, tzinfo=UTC)

    incomplete = summarize_ux_acceptance(required, [_record("ready", submitted_at=now)])
    assert incomplete.status == UXAcceptanceStatus.INCOMPLETE

    needs_changes = summarize_ux_acceptance(
        required,
        [
            _record("ready", submitted_at=now),
            _record("stale", passed=False, submitted_at=now),
        ],
    )
    assert needs_changes.status == UXAcceptanceStatus.NEEDS_CHANGES

    ready = summarize_ux_acceptance(
        required,
        [
            _record("ready", submitted_at=now),
            _record("stale", passed=False, submitted_at=now),
            _record("stale", submitted_at=now + timedelta(minutes=1)),
        ],
    )
    assert ready.status == UXAcceptanceStatus.READY_FOR_OWNER_REVIEW
    assert ready.passed_scenarios == 2
