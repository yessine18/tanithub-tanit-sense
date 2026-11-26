"""Authenticated workflow coordination without accepting client-supplied evidence."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from tanit_sense.agents.forecast_xai_orchestrator import (
    DeterministicForecastXAIOrchestrator,
    WorkflowResultWriter,
)
from tanit_sense.domain.candidate_readiness import (
    OperationalSnapshot,
    PlatformQuantitativeOutput,
    build_candidate_readiness,
)
from tanit_sense.domain.contracts import VersionedContract
from tanit_sense.domain.evidence_assembly import StoreEvidenceInputs, assemble_store_evidence
from tanit_sense.domain.forecast_execution import DeterministicForecastXAIResult
from tanit_sense.domain.orchestration_entry import (
    StoreWorkflowScope,
    build_store_workflow_entry,
)
from tanit_sense.domain.store_agent import StoreAgentContext


class WorkflowExecutionUnavailable(RuntimeError):
    """Raised when governed server-side input adapters are not configured."""


class WorkflowNumericalInputs(VersionedContract):
    evidence: StoreEvidenceInputs
    operational: OperationalSnapshot | None = None
    platform_output: PlatformQuantitativeOutput | None = None


class WorkflowInputProvider(Protocol):
    async def collect(
        self,
        *,
        context: StoreAgentContext,
        scope: StoreWorkflowScope,
    ) -> WorkflowNumericalInputs: ...


class UnavailableWorkflowInputProvider:
    async def collect(
        self,
        *,
        context: StoreAgentContext,
        scope: StoreWorkflowScope,
    ) -> WorkflowNumericalInputs:
        del context, scope
        raise WorkflowExecutionUnavailable(
            "Governed BI, platform, inventory, and supplier adapters are not configured"
        )


class WorkflowExecutionCoordinator:
    """Run the approved deterministic sequence using only server-side provider inputs."""

    def __init__(self, orchestrator: DeterministicForecastXAIOrchestrator | None = None) -> None:
        self._orchestrator = orchestrator or DeterministicForecastXAIOrchestrator()

    async def execute(
        self,
        *,
        context: StoreAgentContext,
        scope: StoreWorkflowScope,
        input_provider: WorkflowInputProvider,
        result_repository: WorkflowResultWriter,
    ) -> tuple[DeterministicForecastXAIResult, bool]:
        now = datetime.now(UTC)
        entry = build_store_workflow_entry(context=context, scope=scope, created_at=now)
        supplied = await input_provider.collect(context=context, scope=scope)
        bundle = assemble_store_evidence(
            context=context,
            entry=entry,
            inputs=supplied.evidence,
            assembled_at=now,
        )
        readiness = build_candidate_readiness(
            bundle=bundle,
            target_type=scope.target_type,
            target_id=scope.target_id,
            requested_horizon_days=scope.horizon_days,
            operational=supplied.operational,
            platform_output=supplied.platform_output,
            evaluated_at=now,
            operational_constraints=context.operational_constraints,
        )
        return await self._orchestrator.run_and_persist(
            readiness,
            repository=result_repository,
        )


class WorkflowResultRepositoryPort(WorkflowResultWriter, Protocol):
    async def get(
        self,
        *,
        tenant_id: UUID,
        workflow_run_id: UUID,
    ) -> DeterministicForecastXAIResult | None: ...


__all__ = [
    "UnavailableWorkflowInputProvider",
    "WorkflowExecutionCoordinator",
    "WorkflowExecutionUnavailable",
    "WorkflowInputProvider",
    "WorkflowNumericalInputs",
    "WorkflowResultRepositoryPort",
]
