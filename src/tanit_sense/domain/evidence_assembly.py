"""Tenant-safe evidence assembly before deterministic candidate construction."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field

from tanit_sense.agents.tools import BIForecastResult, ForecastGrain
from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.domain.external_market import (
    EvidenceFreshnessState,
    MarketEvidenceSnapshot,
    build_market_evidence_snapshot,
)
from tanit_sense.domain.orchestration_entry import (
    StoreWorkflowEntryDecision,
    StoreWorkflowNextNode,
    StoreWorkflowTargetType,
)
from tanit_sense.domain.store_agent import StoreAgentContext
from tanit_sense.ingestion.contracts import (
    ExternalMarketEvidenceRecord,
    PlatformSignalRecord,
    SupplierCatalogRecord,
)


class EvidenceAssemblyState(StrEnum):
    COLLECTED = "COLLECTED"
    COLLECTED_WITH_LIMITATIONS = "COLLECTED_WITH_LIMITATIONS"
    EMPTY = "EMPTY"
    BLOCKED = "BLOCKED"


class EvidenceAssemblyBoundaryError(ValueError):
    """Raised when supplied evidence crosses the verified workflow boundary."""


class EvidenceSourceCounts(VersionedContract):
    bi_results: int = Field(ge=0)
    platform_signals: int = Field(ge=0)
    external_evidence: int = Field(ge=0)
    supplier_constraints: int = Field(ge=0)


class StoreEvidenceInputs(VersionedContract):
    """Records already fetched by trusted adapters, never a public request body."""

    bi_results: list[BIForecastResult] = Field(default_factory=list, max_length=100)
    platform_signals: list[PlatformSignalRecord] = Field(default_factory=list, max_length=500)
    external_evidence: list[ExternalMarketEvidenceRecord] = Field(
        default_factory=list, max_length=500
    )
    supplier_constraints: list[SupplierCatalogRecord] = Field(default_factory=list, max_length=100)


class StoreEvidenceBundle(VersionedContract):
    assembly_id: UUID = Field(default_factory=uuid4)
    workflow_run_id: UUID
    trace_id: UUID
    tenant_id: UUID
    store_id: UUID
    agent_instance_id: UUID
    assembled_at: AwareDateTime
    state: EvidenceAssemblyState
    source_counts: EvidenceSourceCounts
    bi_results: list[BIForecastResult]
    platform_signals: list[PlatformSignalRecord]
    external_market_snapshot: MarketEvidenceSnapshot
    supplier_constraints: list[SupplierCatalogRecord]
    forecast_execution_ready: Literal[False] = False
    limitations: list[str] = Field(default_factory=list, max_length=20)


def _validate_workflow_boundary(
    *, context: StoreAgentContext, entry: StoreWorkflowEntryDecision
) -> None:
    if (entry.tenant_id, entry.store_id, entry.agent_instance_id) != (
        context.tenant_id,
        context.store_id,
        context.agent_instance_id,
    ):
        raise EvidenceAssemblyBoundaryError("workflow entry does not match store-agent context")


def _validate_target(
    *,
    entry: StoreWorkflowEntryDecision,
    bi_results: list[BIForecastResult],
    platform_signals: list[PlatformSignalRecord],
    external_evidence: list[ExternalMarketEvidenceRecord],
    supplier_constraints: list[SupplierCatalogRecord],
) -> None:
    target_type = entry.scope.target_type
    target_id = entry.scope.target_id
    if target_type == StoreWorkflowTargetType.STORE:
        return

    for bi_record in bi_results:
        actual = (
            bi_record.sku_bcu
            if target_type == StoreWorkflowTargetType.SKU
            else bi_record.category_id
        )
        expected_grain = (
            ForecastGrain.STORE_SKU
            if target_type == StoreWorkflowTargetType.SKU
            else ForecastGrain.STORE_CATEGORY
        )
        if bi_record.grain != expected_grain or actual != target_id:
            raise EvidenceAssemblyBoundaryError("BI result does not match workflow target")

    for signal_record in platform_signals:
        actual = (
            signal_record.sku_bcu
            if target_type == StoreWorkflowTargetType.SKU
            else signal_record.category_id
        )
        if actual is not None and actual != target_id:
            raise EvidenceAssemblyBoundaryError("platform signal does not match workflow target")

    expected_entity_type = target_type.value.casefold()
    for external_record in external_evidence:
        if (
            external_record.entity_type.casefold() == expected_entity_type
            and external_record.entity_id != target_id
        ):
            raise EvidenceAssemblyBoundaryError("external evidence does not match workflow target")

    if target_type != StoreWorkflowTargetType.SKU and supplier_constraints:
        raise EvidenceAssemblyBoundaryError(
            "supplier SKU constraints require a SKU workflow target"
        )
    if target_type == StoreWorkflowTargetType.SKU:
        for supplier_record in supplier_constraints:
            if supplier_record.sku_bcu != target_id:
                raise EvidenceAssemblyBoundaryError(
                    "supplier constraint does not match workflow target"
                )


def _validate_tenant_scope(
    *,
    context: StoreAgentContext,
    inputs: StoreEvidenceInputs,
) -> None:
    for bi_record in inputs.bi_results:
        if (bi_record.tenant_id, bi_record.store_id) != (
            context.tenant_id,
            context.store_id,
        ):
            raise EvidenceAssemblyBoundaryError("cross-tenant BI result rejected")
    for signal_record in inputs.platform_signals:
        if (signal_record.tenant_id, signal_record.store_id) != (
            context.tenant_id,
            context.store_id,
        ):
            raise EvidenceAssemblyBoundaryError("cross-tenant platform signal rejected")
    for external_record in inputs.external_evidence:
        if external_record.tenant_id not in {None, context.tenant_id}:
            raise EvidenceAssemblyBoundaryError("cross-tenant external evidence rejected")
        if external_record.store_id not in {None, context.store_id}:
            raise EvidenceAssemblyBoundaryError("cross-store external evidence rejected")
    for supplier_record in inputs.supplier_constraints:
        if supplier_record.tenant_id != context.tenant_id:
            raise EvidenceAssemblyBoundaryError("cross-tenant supplier constraint rejected")


def assemble_store_evidence(
    *,
    context: StoreAgentContext,
    entry: StoreWorkflowEntryDecision,
    inputs: StoreEvidenceInputs,
    assembled_at: datetime,
) -> StoreEvidenceBundle:
    """Validate and collect evidence without claiming forecast readiness."""
    _validate_workflow_boundary(context=context, entry=entry)
    _validate_tenant_scope(context=context, inputs=inputs)
    _validate_target(
        entry=entry,
        bi_results=inputs.bi_results,
        platform_signals=inputs.platform_signals,
        external_evidence=inputs.external_evidence,
        supplier_constraints=inputs.supplier_constraints,
    )

    market_snapshot = build_market_evidence_snapshot(
        inputs.external_evidence,
        evaluated_at=assembled_at,
    )
    counts = EvidenceSourceCounts(
        bi_results=len(inputs.bi_results),
        platform_signals=len(inputs.platform_signals),
        external_evidence=len(inputs.external_evidence),
        supplier_constraints=len(inputs.supplier_constraints),
    )
    total_records = (
        counts.bi_results
        + counts.platform_signals
        + counts.external_evidence
        + counts.supplier_constraints
    )
    limitations: list[str] = []

    if entry.next_node == StoreWorkflowNextNode.END:
        state = EvidenceAssemblyState.BLOCKED
        limitations.append("Workflow entry is blocked; evidence cannot start execution")
    elif total_records == 0:
        state = EvidenceAssemblyState.EMPTY
        limitations.append("No governed evidence records are available")
    else:
        if not inputs.bi_results:
            limitations.append("BI output is unavailable; no BI baseline can be claimed")
        elif any(record.valid_until < assembled_at.date() for record in inputs.bi_results):
            limitations.append("One or more BI results are outside their validity window")
        if not inputs.platform_signals:
            limitations.append("No TanitHub platform signals are available")
        if not inputs.external_evidence:
            limitations.append("Optional external market evidence is unavailable")
        if any(
            assessment.freshness_state != EvidenceFreshnessState.ACTIVE
            for assessment in market_snapshot.assessments
        ):
            limitations.append("External evidence includes inactive validity windows")
        if market_snapshot.conflicting_feature_families:
            limitations.append("External evidence contains conflicting feature families")
        state = (
            EvidenceAssemblyState.COLLECTED_WITH_LIMITATIONS
            if limitations
            else EvidenceAssemblyState.COLLECTED
        )

    return StoreEvidenceBundle(
        workflow_run_id=entry.workflow_run_id,
        trace_id=entry.trace_id,
        tenant_id=context.tenant_id,
        store_id=context.store_id,
        agent_instance_id=context.agent_instance_id,
        assembled_at=assembled_at,
        state=state,
        source_counts=counts,
        bi_results=inputs.bi_results,
        platform_signals=inputs.platform_signals,
        external_market_snapshot=market_snapshot,
        supplier_constraints=inputs.supplier_constraints,
        limitations=limitations,
    )


__all__ = [
    "EvidenceAssemblyBoundaryError",
    "EvidenceAssemblyState",
    "EvidenceSourceCounts",
    "StoreEvidenceBundle",
    "StoreEvidenceInputs",
    "assemble_store_evidence",
]
