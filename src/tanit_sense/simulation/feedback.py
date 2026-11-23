"""Structured UX feedback contracts for the controlled simulation scenarios."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import Field, model_validator

from tanit_sense.domain.contracts import AwareDateTime, VersionedContract


class UXScenarioResult(StrEnum):
    PASS = "PASS"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class UXScenarioFeedbackRecord(VersionedContract):
    """One browser-session evaluation; never demand evidence or purchasing authority."""

    scenario_id: str = Field(pattern="^[a-z0-9-]+$", min_length=3, max_length=80)
    evaluator_role: Literal["STORE_MANAGER"] = "STORE_MANAGER"
    state_understood: bool
    source_understood: bool
    allowed_action_understood: bool
    explanation_helpfulness: int = Field(ge=1, le=5)
    ease_of_review: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=500)
    submitted_at: AwareDateTime
    synthetic_context: Literal[True] = True
    can_be_used_as_demand_evidence: Literal[False] = False
    authorizes_purchase: Literal[False] = False
    result: UXScenarioResult | None = None

    @model_validator(mode="after")
    def calculate_result(self) -> UXScenarioFeedbackRecord:
        passed = (
            self.state_understood
            and self.source_understood
            and self.allowed_action_understood
            and self.explanation_helpfulness >= 3
            and self.ease_of_review >= 3
        )
        expected = UXScenarioResult.PASS if passed else UXScenarioResult.NEEDS_REVIEW
        if self.result is not None and self.result != expected:
            raise ValueError("result must match the deterministic UX acceptance rule")
        object.__setattr__(self, "result", expected)
        return self


class UXAcceptanceStatus(StrEnum):
    INCOMPLETE = "INCOMPLETE"
    NEEDS_CHANGES = "NEEDS_CHANGES"
    READY_FOR_OWNER_REVIEW = "READY_FOR_OWNER_REVIEW"


class UXAcceptanceSummary(VersionedContract):
    required_scenario_ids: set[str] = Field(min_length=1)
    feedback_records: list[UXScenarioFeedbackRecord] = Field(default_factory=list)
    completed_scenarios: int
    passed_scenarios: int
    needs_review_scenarios: int
    status: UXAcceptanceStatus


def summarize_ux_acceptance(
    required_scenario_ids: set[str],
    records: list[UXScenarioFeedbackRecord],
) -> UXAcceptanceSummary:
    """Use the latest record per required scenario and calculate an auditable result."""

    latest_by_scenario: dict[str, UXScenarioFeedbackRecord] = {}
    for record in sorted(records, key=lambda item: item.submitted_at):
        if record.scenario_id in required_scenario_ids:
            latest_by_scenario[record.scenario_id] = record

    completed = len(latest_by_scenario)
    passed = sum(record.result == UXScenarioResult.PASS for record in latest_by_scenario.values())
    needs_review = completed - passed
    if completed < len(required_scenario_ids):
        status = UXAcceptanceStatus.INCOMPLETE
    elif needs_review:
        status = UXAcceptanceStatus.NEEDS_CHANGES
    else:
        status = UXAcceptanceStatus.READY_FOR_OWNER_REVIEW

    return UXAcceptanceSummary(
        required_scenario_ids=required_scenario_ids,
        feedback_records=list(latest_by_scenario.values()),
        completed_scenarios=completed,
        passed_scenarios=passed,
        needs_review_scenarios=needs_review,
        status=status,
    )


__all__ = [
    "UXAcceptanceStatus",
    "UXAcceptanceSummary",
    "UXScenarioFeedbackRecord",
    "UXScenarioResult",
    "summarize_ux_acceptance",
]
