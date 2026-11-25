"""LangGraph slice for deterministic hybrid forecasting and XAI only."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal, Protocol, TypedDict
from uuid import UUID

from langgraph.graph import END, StateGraph

from tanit_sense.agents.tools import HybridForecastEvidence, XAIExplanationEvidence
from tanit_sense.domain.candidate_readiness import (
    CandidateReadinessResult,
    CandidateReadinessState,
)
from tanit_sense.domain.forecast_execution import (
    DeterministicForecastExecutionState,
    DeterministicForecastXAIResult,
)
from tanit_sense.forecasting.hybrid import build_hybrid_forecast
from tanit_sense.forecasting.xai import build_xai_evidence


class ForecastXAIState(TypedDict, total=False):
    readiness: CandidateReadinessResult
    execution_state: DeterministicForecastExecutionState
    forecast: HybridForecastEvidence
    xai: XAIExplanationEvidence


class WorkflowResultWriter(Protocol):
    async def save(
        self,
        *,
        tenant_id: UUID,
        result: DeterministicForecastXAIResult,
    ) -> tuple[DeterministicForecastXAIResult, bool]: ...


class DeterministicForecastXAIOrchestrator:
    """Execute no generative, alert, cart, or purchasing node."""

    def __init__(self) -> None:
        self._graph = self._compile_graph()

    @staticmethod
    def _node_candidate_gate(state: ForecastXAIState) -> dict[str, Any]:
        readiness = state["readiness"]
        execution_state = (
            DeterministicForecastExecutionState.COMPLETED
            if readiness.state == CandidateReadinessState.READY
            else DeterministicForecastExecutionState.BLOCKED
        )
        return {"execution_state": execution_state}

    @staticmethod
    def _route_candidate_gate(state: ForecastXAIState) -> Literal["run", "blocked"]:
        return (
            "run"
            if state["execution_state"] == DeterministicForecastExecutionState.COMPLETED
            else "blocked"
        )

    @staticmethod
    def _node_hybrid_fusion(state: ForecastXAIState) -> dict[str, Any]:
        candidate = state["readiness"].candidate
        if candidate is None:
            raise ValueError("ready candidate is required for deterministic fusion")
        return {"forecast": build_hybrid_forecast(candidate)}

    @staticmethod
    def _node_xai(state: ForecastXAIState) -> dict[str, Any]:
        return {"xai": build_xai_evidence(state["forecast"])}

    def _compile_graph(self) -> Any:
        builder: StateGraph[ForecastXAIState] = StateGraph(ForecastXAIState)
        builder.add_node("node_candidate_gate", self._node_candidate_gate)
        builder.add_node("node_hybrid_fusion", self._node_hybrid_fusion)
        builder.add_node("node_xai", self._node_xai)
        builder.set_entry_point("node_candidate_gate")
        builder.add_conditional_edges(
            "node_candidate_gate",
            self._route_candidate_gate,
            {"run": "node_hybrid_fusion", "blocked": END},
        )
        builder.add_edge("node_hybrid_fusion", "node_xai")
        builder.add_edge("node_xai", END)
        return builder.compile()

    async def run(
        self,
        readiness: CandidateReadinessResult,
    ) -> DeterministicForecastXAIResult:
        final_state: ForecastXAIState = await self._graph.ainvoke({"readiness": readiness})
        executed_at = datetime.now(UTC)
        if final_state["execution_state"] == DeterministicForecastExecutionState.BLOCKED:
            return DeterministicForecastXAIResult(
                workflow_run_id=readiness.workflow_run_id,
                trace_id=readiness.trace_id,
                tenant_id=readiness.tenant_id,
                store_id=readiness.store_id,
                executed_at=executed_at,
                state=DeterministicForecastExecutionState.BLOCKED,
                blockers=readiness.blockers,
                source_references=readiness.source_references,
                limitations=readiness.limitations,
                quantitative_output_produced=False,
            )

        forecast = final_state["forecast"]
        xai = final_state["xai"]
        return DeterministicForecastXAIResult(
            workflow_run_id=readiness.workflow_run_id,
            trace_id=readiness.trace_id,
            tenant_id=readiness.tenant_id,
            store_id=readiness.store_id,
            executed_at=executed_at,
            state=DeterministicForecastExecutionState.COMPLETED,
            forecast=forecast,
            xai=xai,
            source_references={
                **readiness.source_references,
                **{f"forecast_{key}": value for key, value in forecast.source_versions.items()},
            },
            limitations=forecast.limitations,
            quantitative_output_produced=True,
        )

    async def run_and_persist(
        self,
        readiness: CandidateReadinessResult,
        *,
        repository: WorkflowResultWriter,
    ) -> tuple[DeterministicForecastXAIResult, bool]:
        """Execute the deterministic slice and durably create its immutable result."""
        result = await self.run(readiness)
        return await repository.save(tenant_id=readiness.tenant_id, result=result)


__all__ = [
    "DeterministicForecastXAIOrchestrator",
    "ForecastXAIState",
    "WorkflowResultWriter",
]
