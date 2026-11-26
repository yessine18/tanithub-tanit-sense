"""Fail-closed mapping from governed evidence to the deterministic forecast candidate."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from tanit_sense.agents.tools import (
    ForecastDriver,
    MarketEvidenceContext,
    MarketEvidenceFreshness,
    StoreCandidateContext,
)
from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.domain.evidence_assembly import EvidenceAssemblyState, StoreEvidenceBundle
from tanit_sense.domain.orchestration_entry import StoreWorkflowTargetType
from tanit_sense.ingestion.contracts import OperationalConstraints


class PlatformQuantitativeMode(StrEnum):
    BI_ADJUSTMENT = "BI_ADJUSTMENT"
    STANDALONE_FORECAST = "STANDALONE_FORECAST"


class CandidateReadinessState(StrEnum):
    READY = "READY"
    BLOCKED = "BLOCKED"


class CandidateBlocker(StrEnum):
    ASSEMBLY_BLOCKED = "ASSEMBLY_BLOCKED"
    EMPTY_EVIDENCE = "EMPTY_EVIDENCE"
    SKU_TARGET_REQUIRED = "SKU_TARGET_REQUIRED"
    OPERATIONAL_SNAPSHOT_REQUIRED = "OPERATIONAL_SNAPSHOT_REQUIRED"
    SUPPLIER_CONSTRAINT_REQUIRED = "SUPPLIER_CONSTRAINT_REQUIRED"
    AMBIGUOUS_BI_RESULT = "AMBIGUOUS_BI_RESULT"
    AMBIGUOUS_SUPPLIER_CONSTRAINT = "AMBIGUOUS_SUPPLIER_CONSTRAINT"
    NO_QUANTITATIVE_SOURCE = "NO_QUANTITATIVE_SOURCE"
    STALE_QUANTITATIVE_SOURCE = "STALE_QUANTITATIVE_SOURCE"
    HORIZON_MISMATCH = "HORIZON_MISMATCH"
    PLATFORM_MODE_MISMATCH = "PLATFORM_MODE_MISMATCH"


class CandidateMappingBoundaryError(ValueError):
    """Raised when trusted numerical input crosses the workflow scope."""


class OperationalSnapshot(VersionedContract):
    """Approved TanitHub-owned or intake snapshot; not a direct ERP dependency."""

    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    product_title: str = Field(min_length=1, max_length=200)
    current_on_hand: int = Field(ge=0)
    in_transit_units: int = Field(ge=0)
    committed_units: int = Field(ge=0)
    unit_retail_price_tnd: float = Field(gt=0.0)
    std_lead_time_days: float = Field(ge=0.0)
    monthly_budget_remaining_tnd: float | None = Field(default=None, ge=0.0)
    captured_at: AwareDateTime
    source_system: str = Field(min_length=1, max_length=80)
    source_version: str = Field(min_length=1, max_length=120)
    provenance_ref: str = Field(min_length=1, max_length=500)


class PlatformQuantitativeOutput(VersionedContract):
    """Numerical platform-model artifact produced outside the LLM."""

    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    mode: PlatformQuantitativeMode
    horizon_days: int = Field(ge=1, le=365)
    forecast_p50_units: float | None = Field(default=None, ge=0.0)
    forecast_p90_units: float | None = Field(default=None, ge=0.0)
    adjustment_units: float = 0.0
    confidence_score: float = Field(ge=0.0, le=1.0)
    model_version: str = Field(min_length=1, max_length=120)
    generated_at: AwareDateTime
    valid_until: date
    provenance_ref: str = Field(min_length=1, max_length=500)
    drivers: list[ForecastDriver] = Field(default_factory=list, max_length=20)
    limitations: list[str] = Field(default_factory=list, max_length=10)
    producer_type: Literal["DETERMINISTIC_MODEL"] = "DETERMINISTIC_MODEL"

    @model_validator(mode="after")
    def validate_mode(self) -> PlatformQuantitativeOutput:
        has_forecast = self.forecast_p50_units is not None or self.forecast_p90_units is not None
        if self.mode == PlatformQuantitativeMode.STANDALONE_FORECAST:
            if self.forecast_p50_units is None or self.forecast_p90_units is None:
                raise ValueError("standalone platform output requires p50 and p90")
            if self.forecast_p90_units < self.forecast_p50_units:
                raise ValueError("platform p90 must be greater than or equal to p50")
            if self.adjustment_units != 0:
                raise ValueError("standalone platform output cannot also carry an adjustment")
        elif has_forecast:
            raise ValueError("BI adjustment output cannot carry standalone forecast quantiles")
        return self


class CandidateReadinessResult(VersionedContract):
    tenant_id: UUID
    store_id: UUID
    workflow_run_id: UUID
    trace_id: UUID
    evaluated_at: AwareDateTime
    state: CandidateReadinessState
    blockers: list[CandidateBlocker] = Field(default_factory=list)
    candidate: StoreCandidateContext | None = None
    source_references: dict[str, str] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list, max_length=20)
    llm_used: Literal[False] = False

    @model_validator(mode="after")
    def validate_result(self) -> CandidateReadinessResult:
        if self.state == CandidateReadinessState.READY:
            if self.candidate is None or self.blockers:
                raise ValueError("ready result requires a candidate and no blockers")
        elif self.candidate is not None or not self.blockers:
            raise ValueError("blocked result requires blockers and no candidate")
        return self


def _blocked(
    *,
    bundle: StoreEvidenceBundle,
    evaluated_at: datetime,
    blockers: list[CandidateBlocker],
    limitations: list[str],
) -> CandidateReadinessResult:
    return CandidateReadinessResult(
        tenant_id=bundle.tenant_id,
        store_id=bundle.store_id,
        workflow_run_id=bundle.workflow_run_id,
        trace_id=bundle.trace_id,
        evaluated_at=evaluated_at,
        state=CandidateReadinessState.BLOCKED,
        blockers=list(dict.fromkeys(blockers)),
        limitations=limitations,
    )


def _validate_numerical_scope(
    *,
    bundle: StoreEvidenceBundle,
    sku_bcu: str,
    operational: OperationalSnapshot | None,
    platform_output: PlatformQuantitativeOutput | None,
) -> None:
    if operational is not None and (
        operational.tenant_id,
        operational.store_id,
        operational.sku_bcu,
    ) != (bundle.tenant_id, bundle.store_id, sku_bcu):
        raise CandidateMappingBoundaryError("operational snapshot does not match workflow scope")
    if platform_output is not None and (
        platform_output.tenant_id,
        platform_output.store_id,
        platform_output.sku_bcu,
    ) != (bundle.tenant_id, bundle.store_id, sku_bcu):
        raise CandidateMappingBoundaryError("platform output does not match workflow scope")


def build_candidate_readiness(
    *,
    bundle: StoreEvidenceBundle,
    target_type: StoreWorkflowTargetType,
    target_id: str | None,
    requested_horizon_days: int | None,
    operational: OperationalSnapshot | None,
    platform_output: PlatformQuantitativeOutput | None,
    evaluated_at: datetime,
    operational_constraints: OperationalConstraints | None = None,
) -> CandidateReadinessResult:
    """Build one safe candidate or return exact blockers without numerical invention."""
    blockers: list[CandidateBlocker] = []
    limitations = list(bundle.limitations)
    if bundle.state == EvidenceAssemblyState.BLOCKED:
        blockers.append(CandidateBlocker.ASSEMBLY_BLOCKED)
    if bundle.state == EvidenceAssemblyState.EMPTY:
        blockers.append(CandidateBlocker.EMPTY_EVIDENCE)
    if target_type != StoreWorkflowTargetType.SKU or target_id is None:
        blockers.append(CandidateBlocker.SKU_TARGET_REQUIRED)
        return _blocked(
            bundle=bundle,
            evaluated_at=evaluated_at,
            blockers=blockers,
            limitations=limitations,
        )

    _validate_numerical_scope(
        bundle=bundle,
        sku_bcu=target_id,
        operational=operational,
        platform_output=platform_output,
    )
    if operational is None:
        blockers.append(CandidateBlocker.OPERATIONAL_SNAPSHOT_REQUIRED)
    if len(bundle.supplier_constraints) == 0:
        blockers.append(CandidateBlocker.SUPPLIER_CONSTRAINT_REQUIRED)
    elif len(bundle.supplier_constraints) > 1:
        blockers.append(CandidateBlocker.AMBIGUOUS_SUPPLIER_CONSTRAINT)
    if len(bundle.bi_results) > 1:
        blockers.append(CandidateBlocker.AMBIGUOUS_BI_RESULT)

    bi = bundle.bi_results[0] if len(bundle.bi_results) == 1 else None
    if bi is not None and bi.valid_until < evaluated_at.date():
        blockers.append(CandidateBlocker.STALE_QUANTITATIVE_SOURCE)
    if platform_output is not None and platform_output.valid_until < evaluated_at.date():
        blockers.append(CandidateBlocker.STALE_QUANTITATIVE_SOURCE)

    if bi is None and platform_output is None:
        blockers.append(CandidateBlocker.NO_QUANTITATIVE_SOURCE)
    elif bi is None and platform_output is not None:
        if platform_output.mode != PlatformQuantitativeMode.STANDALONE_FORECAST:
            blockers.append(CandidateBlocker.PLATFORM_MODE_MISMATCH)
    elif bi is not None and platform_output is not None:
        if platform_output.mode != PlatformQuantitativeMode.BI_ADJUSTMENT:
            blockers.append(CandidateBlocker.PLATFORM_MODE_MISMATCH)

    expected_horizon = requested_horizon_days
    if expected_horizon is not None:
        if bi is not None and bi.horizon_days != expected_horizon:
            blockers.append(CandidateBlocker.HORIZON_MISMATCH)
        if platform_output is not None and platform_output.horizon_days != expected_horizon:
            blockers.append(CandidateBlocker.HORIZON_MISMATCH)

    if blockers:
        return _blocked(
            bundle=bundle,
            evaluated_at=evaluated_at,
            blockers=blockers,
            limitations=limitations,
        )

    assert operational is not None
    supplier = bundle.supplier_constraints[0]
    platform_is_standalone = (
        platform_output is not None
        and platform_output.mode == PlatformQuantitativeMode.STANDALONE_FORECAST
    )
    platform_p50: float | None = None
    platform_p90: float | None = None
    platform_horizon: int | None = None
    if platform_is_standalone:
        assert platform_output is not None
        platform_p50 = platform_output.forecast_p50_units
        platform_p90 = platform_output.forecast_p90_units
        platform_horizon = platform_output.horizon_days
    candidate = StoreCandidateContext(
        tenant_id=bundle.tenant_id,
        store_id=bundle.store_id,
        sku_bcu=target_id,
        product_title=operational.product_title,
        current_date=evaluated_at.date(),
        bi_forecast=bi,
        platform_forecast_p50_units=platform_p50,
        platform_forecast_p90_units=platform_p90,
        platform_horizon_days=platform_horizon,
        platform_adjustment_units=(
            platform_output.adjustment_units
            if platform_output is not None
            and platform_output.mode == PlatformQuantitativeMode.BI_ADJUSTMENT
            else 0.0
        ),
        platform_model_version=(
            platform_output.model_version if platform_output is not None else None
        ),
        platform_confidence_score=(
            platform_output.confidence_score if platform_output is not None else None
        ),
        evidence_conflict=bool(bundle.external_market_snapshot.conflicting_feature_families),
        drivers=platform_output.drivers if platform_output is not None else [],
        limitations=limitations
        + (platform_output.limitations if platform_output is not None else []),
        market_evidence=[
            MarketEvidenceContext(
                evidence_id=assessment.evidence_id,
                feature_family=assessment.feature_family,
                freshness_state=MarketEvidenceFreshness(assessment.freshness_state.value),
                confidence_score=assessment.confidence_score,
                decay_factor=assessment.decay_factor,
                confidence_weighted_score=assessment.confidence_weighted_score,
                source_version=assessment.source_version,
                provenance_ref=assessment.provenance_ref,
                expires_at=assessment.expires_at,
            )
            for assessment in bundle.external_market_snapshot.assessments
        ],
        current_on_hand=operational.current_on_hand,
        in_transit_units=operational.in_transit_units,
        committed_units=operational.committed_units,
        mean_lead_time_days=float(supplier.delivery_lead_days),
        std_lead_time_days=operational.std_lead_time_days,
        carton_pack_qty=supplier.carton_pack_qty,
        min_order_qty=supplier.min_order_qty,
        unit_retail_price_tnd=operational.unit_retail_price_tnd,
        wholesale_price_tnd=supplier.base_wholesale_price_tnd,
        monthly_budget_remaining_tnd=operational.monthly_budget_remaining_tnd,
        supplier_available_stock=supplier.available_stock,
        supplier_valid_on=supplier.valid_on,
        storage_capacity_units=(
            operational_constraints.storage_capacity_units
            if operational_constraints is not None
            else None
        ),
        accepted_delivery_days=(
            operational_constraints.accepted_delivery_days
            if operational_constraints is not None
            else []
        ),
    )
    source_references = {
        "operational": operational.provenance_ref,
        "supplier": f"supplier:{supplier.supplier_id}:{supplier.valid_on.isoformat()}",
    }
    if bi is not None:
        source_references["bi"] = f"bi:{bi.forecast_id}:{bi.model_version}"
    if platform_output is not None:
        source_references["platform_model"] = platform_output.provenance_ref
    for market_item in candidate.market_evidence:
        source_references[f"external_{market_item.evidence_id}"] = market_item.provenance_ref
    return CandidateReadinessResult(
        tenant_id=bundle.tenant_id,
        store_id=bundle.store_id,
        workflow_run_id=bundle.workflow_run_id,
        trace_id=bundle.trace_id,
        evaluated_at=evaluated_at,
        state=CandidateReadinessState.READY,
        candidate=candidate,
        source_references=source_references,
        limitations=candidate.limitations,
    )


__all__ = [
    "CandidateBlocker",
    "CandidateMappingBoundaryError",
    "CandidateReadinessResult",
    "CandidateReadinessState",
    "OperationalSnapshot",
    "PlatformQuantitativeMode",
    "PlatformQuantitativeOutput",
    "build_candidate_readiness",
]
