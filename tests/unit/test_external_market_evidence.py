from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.domain.external_market import (
    EvidenceFreshnessState,
    ExternalEvidenceQuery,
    InMemoryExternalEvidenceProvider,
    build_market_evidence_snapshot,
    evaluate_external_evidence,
)
from tanit_sense.ingestion.contracts import EvidenceDirection, ExternalMarketEvidenceRecord

NOW = datetime(2026, 11, 23, 12, tzinfo=UTC)


def _evidence(
    *,
    tenant_id: UUID | None = None,
    store_id: UUID | None = None,
    score: float = 0.8,
    direction: EvidenceDirection = EvidenceDirection.POSITIVE,
    feature_family: str | None = "web_trends",
    decay_model: str = "LINEAR_48H",
    valid_from: datetime = NOW - timedelta(hours=12),
    expires_at: datetime = NOW + timedelta(hours=36),
) -> ExternalMarketEvidenceRecord:
    return ExternalMarketEvidenceRecord(
        tenant_id=tenant_id,
        store_id=store_id,
        geo_zone="Grand Tunis",
        entity_type="CATEGORY",
        entity_id="WOMEN",
        evidence_type="WEB_TREND",
        feature_family=feature_family,
        direction=direction,
        normalized_score=score,
        confidence_score=0.75,
        observed_at=valid_from,
        valid_from=valid_from,
        expires_at=expires_at,
        decay_model=decay_model,
        source_uri="https://provider.example/evidence/1",
        source_version="sim-provider-v1",
        provenance_ref="sim:market:1",
    )


def test_linear_decay_is_deterministic_and_does_not_create_units() -> None:
    assessment = evaluate_external_evidence(_evidence(), evaluated_at=NOW)

    assert assessment.freshness_state == EvidenceFreshnessState.ACTIVE
    assert assessment.decay_factor == pytest.approx(0.75)
    assert assessment.decayed_score == pytest.approx(0.6)
    assert assessment.confidence_weighted_score == pytest.approx(0.45)
    assert assessment.usable_for_quantitative_fusion is True
    assert "units" not in assessment.model_dump()


def test_future_expired_and_undisclosed_evidence_are_not_quantitatively_usable() -> None:
    future = _evidence(
        valid_from=NOW + timedelta(hours=1),
        expires_at=NOW + timedelta(hours=49),
    )
    expired = _evidence(
        valid_from=NOW - timedelta(hours=72),
        expires_at=NOW - timedelta(hours=24),
    )
    undisclosed = _evidence(feature_family=None)

    future_result = evaluate_external_evidence(future, evaluated_at=NOW)
    expired_result = evaluate_external_evidence(expired, evaluated_at=NOW)
    undisclosed_result = evaluate_external_evidence(undisclosed, evaluated_at=NOW)

    assert future_result.freshness_state == EvidenceFreshnessState.FUTURE
    assert expired_result.freshness_state == EvidenceFreshnessState.EXPIRED
    assert future_result.decay_factor == expired_result.decay_factor == 0
    assert future_result.usable_for_quantitative_fusion is False
    assert expired_result.usable_for_quantitative_fusion is False
    assert undisclosed_result.usable_for_quantitative_fusion is False
    assert any("undisclosed" in item for item in undisclosed_result.limitations)


def test_opposing_active_evidence_is_flagged_without_resolving_the_conflict() -> None:
    positive = _evidence()
    negative = _evidence(score=-0.4, direction=EvidenceDirection.NEGATIVE)

    snapshot = build_market_evidence_snapshot([positive, negative], evaluated_at=NOW)

    assert snapshot.conflicting_feature_families == ["web_trends"]
    assert len(snapshot.assessments) == 2


def test_provider_adapter_enforces_tenant_store_and_geography_scope() -> None:
    tenant_id, other_tenant, store_id = uuid4(), uuid4(), uuid4()
    global_record = _evidence()
    tenant_record = _evidence(tenant_id=tenant_id, store_id=store_id)
    other_record = _evidence(tenant_id=other_tenant, store_id=store_id)
    provider = InMemoryExternalEvidenceProvider([global_record, tenant_record, other_record])

    records = provider.fetch(
        ExternalEvidenceQuery(
            tenant_id=tenant_id,
            store_id=store_id,
            geo_zone="grand tunis",
            entity_type="CATEGORY",
            entity_id="WOMEN",
        )
    )

    assert {record.evidence_id for record in records} == {
        global_record.evidence_id,
        tenant_record.evidence_id,
    }


def test_direction_and_score_must_agree() -> None:
    with pytest.raises(ValidationError, match="positive evidence"):
        _evidence(score=-0.2, direction=EvidenceDirection.POSITIVE)


def test_unsupported_decay_model_is_rejected_during_evaluation() -> None:
    with pytest.raises(ValueError, match="unsupported evidence decay model"):
        evaluate_external_evidence(_evidence(decay_model="MAGIC"), evaluated_at=NOW)

    with pytest.raises(ValueError, match="greater than zero"):
        evaluate_external_evidence(_evidence(decay_model="LINEAR_0H"), evaluated_at=NOW)
