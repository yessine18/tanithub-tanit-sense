"""Unit-free market feature vectors and proxy evaluation without sales outcome labels."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import Field

from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.domain.external_market import (
    EvidenceFreshnessState,
    ExternalEvidenceAssessment,
    MarketEvidenceSnapshot,
)


class MarketFeatureState(StrEnum):
    AVAILABLE = "AVAILABLE"
    CONFLICTING = "CONFLICTING"
    NO_USABLE_EVIDENCE = "NO_USABLE_EVIDENCE"


class MarketFeatureValue(VersionedContract):
    feature_family: str = Field(min_length=1, max_length=120)
    state: MarketFeatureState
    normalized_value: float | None = Field(default=None, ge=-1.0, le=1.0)
    source_count: int = Field(ge=0)
    freshest_observed_at: AwareDateTime | None = None
    evidence_references: list[str] = Field(default_factory=list)
    source_versions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class MarketFeatureVector(VersionedContract):
    tenant_id: UUID
    store_id: UUID
    entity_type: str = Field(min_length=1, max_length=40)
    entity_id: str = Field(min_length=1, max_length=120)
    evaluated_at: AwareDateTime
    features: list[MarketFeatureValue]
    accuracy_claims_permitted: Literal[False] = False
    produces_forecast_units: Literal[False] = False


class MarketFeatureReadinessReport(VersionedContract):
    evaluated_at: AwareDateTime
    total_evidence_count: int = Field(ge=0)
    active_evidence_ratio: float = Field(ge=0.0, le=1.0)
    feature_disclosure_ratio: float = Field(ge=0.0, le=1.0)
    provenance_completeness_ratio: float = Field(ge=0.0, le=1.0)
    quantitatively_usable_ratio: float = Field(ge=0.0, le=1.0)
    expected_family_coverage_ratio: float = Field(ge=0.0, le=1.0)
    conflicting_family_count: int = Field(ge=0)
    missing_expected_families: list[str] = Field(default_factory=list)
    outcome_labels_available: Literal[False] = False
    proxy_metrics_only: Literal[True] = True
    accuracy_claims_permitted: Literal[False] = False


class MarketFeatureStabilityReport(VersionedContract):
    previous_evaluated_at: AwareDateTime
    current_evaluated_at: AwareDateTime
    normalized_deltas: dict[str, float] = Field(default_factory=dict)
    added_families: list[str] = Field(default_factory=list)
    removed_families: list[str] = Field(default_factory=list)
    conflicting_families: list[str] = Field(default_factory=list)
    proxy_metrics_only: Literal[True] = True
    accuracy_claims_permitted: Literal[False] = False


def _scope_assessments(
    assessments: list[ExternalEvidenceAssessment],
    *,
    tenant_id: UUID,
    store_id: UUID,
    entity_type: str,
    entity_id: str,
) -> list[ExternalEvidenceAssessment]:
    for item in assessments:
        if item.tenant_id not in {None, tenant_id}:
            raise ValueError("market snapshot contains cross-tenant evidence")
        if item.store_id not in {None, store_id}:
            raise ValueError("market snapshot contains evidence for another store")
    return [
        item
        for item in assessments
        if item.entity_type == entity_type and item.entity_id == entity_id
    ]


def _available_feature(
    family: str,
    items: list[ExternalEvidenceAssessment],
) -> MarketFeatureValue:
    confidence_total = sum(item.confidence_score for item in items)
    normalized_value = (
        sum(item.confidence_weighted_score for item in items) / confidence_total
        if confidence_total > 0
        else 0.0
    )
    return MarketFeatureValue(
        feature_family=family,
        state=MarketFeatureState.AVAILABLE,
        normalized_value=normalized_value,
        source_count=len(items),
        freshest_observed_at=max(item.observed_at for item in items),
        evidence_references=sorted({item.provenance_ref for item in items}),
        source_versions=sorted({item.source_version for item in items}),
    )


def build_market_feature_vector(
    snapshot: MarketEvidenceSnapshot,
    *,
    tenant_id: UUID,
    store_id: UUID,
    entity_type: str,
    entity_id: str,
    expected_feature_families: set[str],
) -> MarketFeatureVector:
    """Aggregate governed evidence into normalized features without producing demand units."""

    scoped = _scope_assessments(
        snapshot.assessments,
        tenant_id=tenant_id,
        store_id=store_id,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    usable_by_family: dict[str, list[ExternalEvidenceAssessment]] = {}
    for item in scoped:
        if item.usable_for_quantitative_fusion and item.feature_family is not None:
            usable_by_family.setdefault(item.feature_family, []).append(item)

    families = expected_feature_families | set(usable_by_family)
    features: list[MarketFeatureValue] = []
    for family in sorted(families):
        items = usable_by_family.get(family, [])
        if family in snapshot.conflicting_feature_families:
            features.append(
                MarketFeatureValue(
                    feature_family=family,
                    state=MarketFeatureState.CONFLICTING,
                    source_count=len(items),
                    freshest_observed_at=(
                        max(item.observed_at for item in items) if items else None
                    ),
                    evidence_references=sorted({item.provenance_ref for item in items}),
                    source_versions=sorted({item.source_version for item in items}),
                    limitations=["Opposing active evidence requires governed resolution"],
                )
            )
        elif items:
            features.append(_available_feature(family, items))
        else:
            features.append(
                MarketFeatureValue(
                    feature_family=family,
                    state=MarketFeatureState.NO_USABLE_EVIDENCE,
                    source_count=0,
                    limitations=["No active, disclosed, non-conflicting evidence is available"],
                )
            )

    return MarketFeatureVector(
        tenant_id=tenant_id,
        store_id=store_id,
        entity_type=entity_type,
        entity_id=entity_id,
        evaluated_at=snapshot.evaluated_at,
        features=features,
    )


def evaluate_market_feature_readiness(
    snapshot: MarketEvidenceSnapshot,
    vector: MarketFeatureVector,
    *,
    expected_feature_families: set[str],
) -> MarketFeatureReadinessReport:
    """Report proxy data readiness only; no forecast accuracy metric is computed."""

    total = len(snapshot.assessments)

    def ratio(count: int) -> float:
        return count / total if total else 0.0

    active = sum(
        item.freshness_state == EvidenceFreshnessState.ACTIVE for item in snapshot.assessments
    )
    disclosed = sum(item.feature_family is not None for item in snapshot.assessments)
    provenance_complete = sum(
        bool(item.provenance_ref and item.source_uri and item.source_version)
        for item in snapshot.assessments
    )
    usable = sum(item.usable_for_quantitative_fusion for item in snapshot.assessments)
    available_families = {
        item.feature_family
        for item in vector.features
        if item.state == MarketFeatureState.AVAILABLE
    }
    missing = sorted(expected_feature_families - available_families)
    expected_coverage = (
        len(expected_feature_families & available_families) / len(expected_feature_families)
        if expected_feature_families
        else 1.0
    )
    return MarketFeatureReadinessReport(
        evaluated_at=snapshot.evaluated_at,
        total_evidence_count=total,
        active_evidence_ratio=ratio(active),
        feature_disclosure_ratio=ratio(disclosed),
        provenance_completeness_ratio=ratio(provenance_complete),
        quantitatively_usable_ratio=ratio(usable),
        expected_family_coverage_ratio=expected_coverage,
        conflicting_family_count=len(snapshot.conflicting_feature_families),
        missing_expected_families=missing,
    )


def compare_market_feature_vectors(
    previous: MarketFeatureVector,
    current: MarketFeatureVector,
) -> MarketFeatureStabilityReport:
    """Compare normalized snapshots as a stability proxy, never as an accuracy measure."""

    previous_scope = (
        previous.tenant_id,
        previous.store_id,
        previous.entity_type,
        previous.entity_id,
    )
    current_scope = (
        current.tenant_id,
        current.store_id,
        current.entity_type,
        current.entity_id,
    )
    if previous_scope != current_scope:
        raise ValueError("market feature vectors must have identical tenant/store/entity scope")
    if current.evaluated_at < previous.evaluated_at:
        raise ValueError("current market feature vector cannot precede the previous vector")

    previous_available = {
        item.feature_family: item.normalized_value
        for item in previous.features
        if item.state == MarketFeatureState.AVAILABLE and item.normalized_value is not None
    }
    current_available = {
        item.feature_family: item.normalized_value
        for item in current.features
        if item.state == MarketFeatureState.AVAILABLE and item.normalized_value is not None
    }
    shared = set(previous_available) & set(current_available)
    deltas = {
        family: current_available[family] - previous_available[family] for family in sorted(shared)
    }
    conflicts = sorted(
        item.feature_family
        for item in current.features
        if item.state == MarketFeatureState.CONFLICTING
    )
    return MarketFeatureStabilityReport(
        previous_evaluated_at=previous.evaluated_at,
        current_evaluated_at=current.evaluated_at,
        normalized_deltas=deltas,
        added_families=sorted(set(current_available) - set(previous_available)),
        removed_families=sorted(set(previous_available) - set(current_available)),
        conflicting_families=conflicts,
    )
