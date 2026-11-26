"""Output contract for the deterministic forecast and XAI graph slice."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from tanit_sense.agents.tools import HybridForecastEvidence, XAIExplanationEvidence
from tanit_sense.domain.candidate_readiness import CandidateBlocker
from tanit_sense.domain.cart_preparation import CartPreparationOutcome
from tanit_sense.domain.contracts import AwareDateTime, VersionedContract


class DeterministicForecastExecutionState(StrEnum):
    COMPLETED = "COMPLETED"
    BLOCKED = "BLOCKED"


class DeterministicForecastXAIResult(VersionedContract):
    workflow_run_id: UUID
    trace_id: UUID
    tenant_id: UUID
    store_id: UUID
    executed_at: AwareDateTime
    state: DeterministicForecastExecutionState
    blockers: list[CandidateBlocker] = Field(default_factory=list)
    forecast: HybridForecastEvidence | None = None
    xai: XAIExplanationEvidence | None = None
    source_references: dict[str, str] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list, max_length=30)
    quantitative_output_produced: bool
    llm_used: Literal[False] = False
    alert_emitted: Literal[False] = False
    cart_preparation: CartPreparationOutcome | None = None
    cart_prepared: bool = False
    purchasing_authorized: Literal[False] = False

    @model_validator(mode="after")
    def validate_execution_result(self) -> DeterministicForecastXAIResult:
        if self.state == DeterministicForecastExecutionState.COMPLETED:
            if self.forecast is None or self.xai is None or self.blockers:
                raise ValueError("completed execution requires forecast and XAI without blockers")
            if not self.quantitative_output_produced:
                raise ValueError("completed execution must declare its quantitative output")
            if (
                self.forecast.tenant_id,
                self.forecast.store_id,
                self.forecast.sku_bcu,
                self.forecast.final_p50_units,
                self.forecast.final_p90_units,
                self.forecast.confidence_score,
            ) != (
                self.xai.tenant_id,
                self.xai.store_id,
                self.xai.sku_bcu,
                self.xai.interval_low_units,
                self.xai.interval_high_units,
                self.xai.confidence_score,
            ):
                raise ValueError("XAI artifact does not match deterministic forecast output")
            if self.forecast.market_evidence != self.xai.market_evidence:
                raise ValueError("XAI market evidence does not match deterministic forecast output")
            if self.cart_prepared != (
                self.cart_preparation is not None and self.cart_preparation.cart_prepared
            ):
                raise ValueError("cart_prepared must match the deterministic cart outcome")
            if self.cart_preparation is not None:
                proposal = self.cart_preparation.proposal
                if proposal is not None and (
                    proposal.tenant_id,
                    proposal.store_id,
                ) != (self.tenant_id, self.store_id):
                    raise ValueError("cart proposal does not match workflow tenant/store")
        elif (
            self.forecast is not None
            or self.xai is not None
            or self.cart_preparation is not None
            or self.cart_prepared
            or not self.blockers
            or self.quantitative_output_produced
        ):
            raise ValueError("blocked execution requires blockers and no quantitative artifacts")
        return self


__all__ = [
    "DeterministicForecastExecutionState",
    "DeterministicForecastXAIResult",
]
