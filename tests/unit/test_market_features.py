from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from tanit_sense.domain.external_market import build_market_evidence_snapshot
from tanit_sense.forecasting.backtest import evaluate_prediction_series
from tanit_sense.forecasting.market_features import (
    MarketFeatureState,
    MarketFeatureValue,
    MarketFeatureVector,
    build_market_feature_vector,
    compare_market_feature_vectors,
    evaluate_market_feature_readiness,
)
from tanit_sense.ingestion.contracts import EvidenceDirection, ExternalMarketEvidenceRecord

NOW = datetime(2026, 11, 23, 12, tzinfo=UTC)


def _evidence(
    tenant_id: UUID,
    store_id: UUID,
    *,
    family: str = "web_trends",
    score: float = 0.8,
    confidence: float = 0.75,
    direction: EvidenceDirection = EvidenceDirection.POSITIVE,
    provenance: str = "sim:trend:1",
) -> ExternalMarketEvidenceRecord:
    return ExternalMarketEvidenceRecord(
        tenant_id=tenant_id,
        store_id=store_id,
        geo_zone="Grand Tunis",
        entity_type="CATEGORY",
        entity_id="WOMEN",
        evidence_type="WEB_TREND",
        feature_family=family,
        direction=direction,
        normalized_score=score,
        confidence_score=confidence,
        observed_at=NOW - timedelta(hours=1),
        valid_from=NOW - timedelta(hours=1),
        expires_at=NOW + timedelta(hours=23),
        decay_model="NONE",
        source_uri=f"https://provider.example/{provenance}",
        source_version="sim-provider-v1",
        provenance_ref=provenance,
    )


def test_market_vector_aggregates_normalized_evidence_without_units() -> None:
    tenant_id, store_id = uuid4(), uuid4()
    records = [
        _evidence(tenant_id, store_id, score=0.8, provenance="sim:trend:1"),
        _evidence(tenant_id, store_id, score=0.4, provenance="sim:trend:2"),
    ]
    snapshot = build_market_evidence_snapshot(records, evaluated_at=NOW)

    vector = build_market_feature_vector(
        snapshot,
        tenant_id=tenant_id,
        store_id=store_id,
        entity_type="CATEGORY",
        entity_id="WOMEN",
        expected_feature_families={"web_trends", "weather"},
    )

    web = next(item for item in vector.features if item.feature_family == "web_trends")
    weather = next(item for item in vector.features if item.feature_family == "weather")
    assert web.state == MarketFeatureState.AVAILABLE
    assert web.normalized_value == pytest.approx(0.6)
    assert web.source_count == 2
    assert weather.state == MarketFeatureState.NO_USABLE_EVIDENCE
    assert vector.accuracy_claims_permitted is False
    assert vector.produces_forecast_units is False
    assert "units" not in vector.model_dump()


def test_conflicting_family_has_no_aggregate_value() -> None:
    tenant_id, store_id = uuid4(), uuid4()
    records = [
        _evidence(tenant_id, store_id, score=0.8),
        _evidence(
            tenant_id,
            store_id,
            score=-0.5,
            direction=EvidenceDirection.NEGATIVE,
            provenance="sim:trend:negative",
        ),
    ]
    snapshot = build_market_evidence_snapshot(records, evaluated_at=NOW)

    vector = build_market_feature_vector(
        snapshot,
        tenant_id=tenant_id,
        store_id=store_id,
        entity_type="CATEGORY",
        entity_id="WOMEN",
        expected_feature_families={"web_trends"},
    )

    feature = vector.features[0]
    assert feature.state == MarketFeatureState.CONFLICTING
    assert feature.normalized_value is None
    assert "resolution" in feature.limitations[0]


def test_readiness_metrics_are_proxies_and_never_accuracy_claims() -> None:
    tenant_id, store_id = uuid4(), uuid4()
    records = [_evidence(tenant_id, store_id)]
    snapshot = build_market_evidence_snapshot(records, evaluated_at=NOW)
    expected = {"web_trends", "weather"}
    vector = build_market_feature_vector(
        snapshot,
        tenant_id=tenant_id,
        store_id=store_id,
        entity_type="CATEGORY",
        entity_id="WOMEN",
        expected_feature_families=expected,
    )

    report = evaluate_market_feature_readiness(
        snapshot,
        vector,
        expected_feature_families=expected,
    )

    assert report.active_evidence_ratio == 1
    assert report.feature_disclosure_ratio == 1
    assert report.provenance_completeness_ratio == 1
    assert report.quantitatively_usable_ratio == 1
    assert report.expected_family_coverage_ratio == 0.5
    assert report.missing_expected_families == ["weather"]
    assert report.outcome_labels_available is False
    assert report.proxy_metrics_only is True
    assert report.accuracy_claims_permitted is False


def test_cross_tenant_snapshot_is_rejected() -> None:
    tenant_id, other_tenant, store_id = uuid4(), uuid4(), uuid4()
    snapshot = build_market_evidence_snapshot(
        [_evidence(other_tenant, store_id)],
        evaluated_at=NOW,
    )

    with pytest.raises(ValueError, match="cross-tenant"):
        build_market_feature_vector(
            snapshot,
            tenant_id=tenant_id,
            store_id=store_id,
            entity_type="CATEGORY",
            entity_id="WOMEN",
            expected_feature_families={"web_trends"},
        )


def test_snapshot_comparison_reports_stability_not_accuracy() -> None:
    tenant_id, store_id = uuid4(), uuid4()
    previous = MarketFeatureVector(
        tenant_id=tenant_id,
        store_id=store_id,
        entity_type="CATEGORY",
        entity_id="WOMEN",
        evaluated_at=NOW,
        features=[
            MarketFeatureValue(
                feature_family="web_trends",
                state=MarketFeatureState.AVAILABLE,
                normalized_value=0.4,
                source_count=1,
            ),
            MarketFeatureValue(
                feature_family="weather",
                state=MarketFeatureState.AVAILABLE,
                normalized_value=-0.2,
                source_count=1,
            ),
        ],
    )
    current = MarketFeatureVector(
        tenant_id=tenant_id,
        store_id=store_id,
        entity_type="CATEGORY",
        entity_id="WOMEN",
        evaluated_at=NOW + timedelta(hours=1),
        features=[
            MarketFeatureValue(
                feature_family="web_trends",
                state=MarketFeatureState.AVAILABLE,
                normalized_value=0.6,
                source_count=2,
            ),
            MarketFeatureValue(
                feature_family="local_events",
                state=MarketFeatureState.AVAILABLE,
                normalized_value=0.3,
                source_count=1,
            ),
        ],
    )

    report = compare_market_feature_vectors(previous, current)

    assert report.normalized_deltas["web_trends"] == pytest.approx(0.2)
    assert report.added_families == ["local_events"]
    assert report.removed_families == ["weather"]
    assert report.proxy_metrics_only is True
    assert report.accuracy_claims_permitted is False


def test_accuracy_metrics_are_blocked_without_governed_real_outcomes() -> None:
    with pytest.raises(ValueError, match="governed outcome labels"):
        evaluate_prediction_series(
            series_name="simulation",
            actuals=[10, 12],
            predictions=[11, 11],
        )

    with pytest.raises(ValueError, match="synthetic data"):
        evaluate_prediction_series(
            series_name="simulation",
            actuals=[10, 12],
            predictions=[11, 11],
            outcome_labels_available=True,
            synthetic_only=True,
        )
