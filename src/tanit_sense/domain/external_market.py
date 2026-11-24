"""Deterministic freshness, decay, and conflict handling for external market evidence."""

from __future__ import annotations

import re
from datetime import datetime
from enum import StrEnum
from math import pow
from typing import Protocol
from uuid import UUID

from pydantic import Field

from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.ingestion.contracts import ExternalMarketEvidenceRecord

_LINEAR_HOURS = re.compile(r"^LINEAR_(\d+(?:\.\d+)?)H$")
_HALF_LIFE_HOURS = re.compile(r"^EXPONENTIAL_HALF_LIFE_(\d+(?:\.\d+)?)H$")


class EvidenceFreshnessState(StrEnum):
    FUTURE = "FUTURE"
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"


class ExternalEvidenceQuery(VersionedContract):
    tenant_id: UUID
    store_id: UUID | None = None
    geo_zone: str = Field(min_length=1, max_length=120)
    entity_type: str | None = Field(default=None, max_length=40)
    entity_id: str | None = Field(default=None, max_length=120)


class ExternalEvidenceAssessment(VersionedContract):
    evidence_id: UUID
    tenant_id: UUID | None = None
    store_id: UUID | None = None
    geo_zone: str
    entity_type: str
    entity_id: str
    evidence_type: str
    feature_family: str | None = None
    freshness_state: EvidenceFreshnessState
    original_score: float = Field(ge=-1.0, le=1.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    decay_factor: float = Field(ge=0.0, le=1.0)
    decayed_score: float = Field(ge=-1.0, le=1.0)
    confidence_weighted_score: float = Field(ge=-1.0, le=1.0)
    usable_for_quantitative_fusion: bool
    observed_at: AwareDateTime
    valid_from: AwareDateTime
    expires_at: AwareDateTime
    source_uri: str
    source_version: str
    provenance_ref: str
    limitations: list[str] = Field(default_factory=list, max_length=10)


class MarketEvidenceSnapshot(VersionedContract):
    evaluated_at: AwareDateTime
    assessments: list[ExternalEvidenceAssessment]
    conflicting_feature_families: list[str] = Field(default_factory=list)


class ExternalEvidenceProviderPort(Protocol):
    def fetch(self, query: ExternalEvidenceQuery) -> list[ExternalMarketEvidenceRecord]: ...


class InMemoryExternalEvidenceProvider:
    """Test provider only; no live web, weather, or social API is connected."""

    def __init__(self, records: list[ExternalMarketEvidenceRecord]) -> None:
        self._records = list(records)

    def fetch(self, query: ExternalEvidenceQuery) -> list[ExternalMarketEvidenceRecord]:
        return [
            record
            for record in self._records
            if record.tenant_id in {None, query.tenant_id}
            and record.store_id in {None, query.store_id}
            and record.geo_zone.casefold() == query.geo_zone.casefold()
            and (query.entity_type is None or record.entity_type == query.entity_type)
            and (query.entity_id is None or record.entity_id == query.entity_id)
        ]


def _hours_between(start: datetime, end: datetime) -> float:
    return max(0.0, (end - start).total_seconds() / 3600.0)


def _decay_factor(record: ExternalMarketEvidenceRecord, evaluated_at: datetime) -> float:
    model = record.decay_model.upper()
    age_hours = _hours_between(max(record.valid_from, record.observed_at), evaluated_at)
    if model == "NONE":
        return 1.0
    if model == "LINEAR_TO_EXPIRY":
        total = _hours_between(record.valid_from, record.expires_at)
        remaining = _hours_between(evaluated_at, record.expires_at)
        return min(1.0, max(0.0, remaining / total))
    linear = _LINEAR_HOURS.fullmatch(model)
    if linear:
        window_hours = float(linear.group(1))
        if window_hours <= 0:
            raise ValueError("linear decay window must be greater than zero hours")
        return max(0.0, 1.0 - age_hours / window_hours)
    half_life = _HALF_LIFE_HOURS.fullmatch(model)
    if half_life:
        half_life_hours = float(half_life.group(1))
        if half_life_hours <= 0:
            raise ValueError("evidence half-life must be greater than zero hours")
        return pow(0.5, age_hours / half_life_hours)
    raise ValueError(f"unsupported evidence decay model: {record.decay_model}")


def evaluate_external_evidence(
    record: ExternalMarketEvidenceRecord,
    *,
    evaluated_at: AwareDateTime,
) -> ExternalEvidenceAssessment:
    """Evaluate one evidence item without converting it into forecast units."""

    limitations: list[str] = []
    if evaluated_at < record.valid_from:
        freshness = EvidenceFreshnessState.FUTURE
        factor = 0.0
        limitations.append("Evidence validity window has not started")
    elif evaluated_at > record.expires_at:
        freshness = EvidenceFreshnessState.EXPIRED
        factor = 0.0
        limitations.append("Evidence validity window has expired")
    else:
        freshness = EvidenceFreshnessState.ACTIVE
        factor = _decay_factor(record, evaluated_at)

    if record.feature_family is None:
        limitations.append("Feature family is undisclosed; quantitative fusion is blocked")
    if factor == 0.0 and freshness == EvidenceFreshnessState.ACTIVE:
        limitations.append("Evidence decay window is exhausted")

    decayed_score = record.normalized_score * factor
    weighted_score = decayed_score * record.confidence_score
    usable = (
        freshness == EvidenceFreshnessState.ACTIVE
        and factor > 0.0
        and record.feature_family is not None
    )
    return ExternalEvidenceAssessment(
        evidence_id=record.evidence_id,
        tenant_id=record.tenant_id,
        store_id=record.store_id,
        geo_zone=record.geo_zone,
        entity_type=record.entity_type,
        entity_id=record.entity_id,
        evidence_type=record.evidence_type,
        feature_family=record.feature_family,
        freshness_state=freshness,
        original_score=record.normalized_score,
        confidence_score=record.confidence_score,
        decay_factor=factor,
        decayed_score=decayed_score,
        confidence_weighted_score=weighted_score,
        usable_for_quantitative_fusion=usable,
        observed_at=record.observed_at,
        valid_from=record.valid_from,
        expires_at=record.expires_at,
        source_uri=record.source_uri,
        source_version=record.source_version,
        provenance_ref=record.provenance_ref,
        limitations=limitations,
    )


def build_market_evidence_snapshot(
    records: list[ExternalMarketEvidenceRecord],
    *,
    evaluated_at: AwareDateTime,
) -> MarketEvidenceSnapshot:
    """Build a deterministic snapshot and flag opposing active evidence by feature family."""

    assessments = [
        evaluate_external_evidence(record, evaluated_at=evaluated_at) for record in records
    ]
    signs_by_family: dict[str, set[int]] = {}
    for assessment in assessments:
        if not assessment.usable_for_quantitative_fusion or assessment.feature_family is None:
            continue
        score = assessment.confidence_weighted_score
        sign = 1 if score > 0 else -1 if score < 0 else 0
        signs_by_family.setdefault(assessment.feature_family, set()).add(sign)
    conflicts = sorted(
        family for family, signs in signs_by_family.items() if 1 in signs and -1 in signs
    )
    return MarketEvidenceSnapshot(
        evaluated_at=evaluated_at,
        assessments=assessments,
        conflicting_feature_families=conflicts,
    )
