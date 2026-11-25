from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from tanit_sense.agents.tools import (
    BIForecastResult,
    EvidenceOverlapPolicy,
    ForecastDriver,
    ForecastState,
    StoreCandidateContext,
)
from tanit_sense.forecasting.hybrid import build_hybrid_forecast


def _candidate(
    *,
    bi_feature_families: set[str] | None = None,
    driver_feature_family: str | None = "web_trends",
    overlap_policy: EvidenceOverlapPolicy = EvidenceOverlapPolicy.EXCLUDE_IF_BI_USED,
) -> StoreCandidateContext:
    tenant_id, store_id = uuid4(), uuid4()
    bi = BIForecastResult(
        tenant_id=tenant_id,
        store_id=store_id,
        sku_bcu="SKU-1",
        horizon_days=7,
        generated_at=datetime(2026, 11, 22, tzinfo=UTC),
        data_cutoff=date(2026, 11, 21),
        valid_until=date(2026, 11, 30),
        model_version="bi-v1",
        p50_units=70,
        p90_units=90,
        confidence_score=0.82,
        confidence_definition="Synthetic workflow confidence",
        feature_families=bi_feature_families or {"sales_history", "seasonality"},
    )
    return StoreCandidateContext(
        tenant_id=tenant_id,
        store_id=store_id,
        sku_bcu="SKU-1",
        current_date=date(2026, 11, 23),
        bi_forecast=bi,
        platform_adjustment_units=5,
        platform_model_version="platform-v1",
        platform_confidence_score=0.78,
        drivers=[
            ForecastDriver(
                feature="local web trend",
                feature_family=driver_feature_family,
                contribution_units=5,
                evidence_ref="sim:trend:1",
                overlap_policy=overlap_policy,
            )
        ],
        current_on_hand=0,
        mean_lead_time_days=3,
        carton_pack_qty=6,
        min_order_qty=12,
        unit_retail_price_tnd=40,
        wholesale_price_tnd=20,
    )


def test_fresh_independent_platform_evidence_adjusts_bi_baseline() -> None:
    result = build_hybrid_forecast(_candidate())

    assert result.state == ForecastState.READY
    assert result.bi_baseline_p50_units == 70
    assert result.platform_adjustment_units == 5
    assert result.final_p50_units == 75
    assert result.final_p90_units == 95
    assert result.confidence_score == 0.78
    assert result.anomaly_flags == []


def test_overlapping_driver_is_excluded_by_default() -> None:
    result = build_hybrid_forecast(
        _candidate(
            bi_feature_families={"sales_history", "seasonality"},
            driver_feature_family="seasonality",
        )
    )

    assert result.platform_adjustment_units == 0
    assert result.final_p50_units == 70
    assert result.drivers == []
    assert "FEATURE_OVERLAP_EXCLUDED" in result.anomaly_flags
    assert any("excluded because BI already uses" in item for item in result.limitations)


def test_residualized_overlapping_driver_is_retained() -> None:
    result = build_hybrid_forecast(
        _candidate(
            bi_feature_families={"seasonality"},
            driver_feature_family="seasonality",
            overlap_policy=EvidenceOverlapPolicy.RESIDUALIZED,
        )
    )

    assert result.platform_adjustment_units == 5
    assert result.final_p50_units == 75
    assert len(result.drivers) == 1
    assert "FEATURE_OVERLAP_EXCLUDED" not in result.anomaly_flags


def test_undisclosed_driver_family_is_visible_as_limitation() -> None:
    result = build_hybrid_forecast(_candidate(driver_feature_family=None))

    assert result.final_p50_units == 75
    assert "FEATURE_FAMILY_UNDISCLOSED" in result.anomaly_flags
    assert any("overlap could not be verified" in item for item in result.limitations)


def test_future_bi_cutoff_is_rejected() -> None:
    candidate = _candidate()
    future_bi = candidate.bi_forecast.model_copy(update={"data_cutoff": date(2026, 11, 24)})

    with pytest.raises(ValueError, match="data_cutoff cannot be in the future"):
        build_hybrid_forecast(candidate.model_copy(update={"bi_forecast": future_bi}))


def test_missing_bi_uses_explicit_platform_cold_start() -> None:
    candidate = _candidate().model_copy(
        update={
            "bi_forecast": None,
            "platform_forecast_p50_units": 40,
            "platform_forecast_p90_units": 70,
            "platform_horizon_days": 7,
            "platform_adjustment_units": 0,
        }
    )

    result = build_hybrid_forecast(candidate)

    assert result.state == ForecastState.COLD_START
    assert result.bi_baseline_p50_units is None
    assert result.final_p50_units == 40
    assert result.final_p90_units == 70
    assert {"COLD_START", "BI_MISSING"}.issubset(result.anomaly_flags)


def test_missing_all_quantitative_sources_abstains_with_zero() -> None:
    candidate = _candidate().model_copy(
        update={
            "bi_forecast": None,
            "platform_forecast_p50_units": None,
            "platform_forecast_p90_units": None,
            "platform_adjustment_units": 0,
            "platform_confidence_score": None,
            "drivers": [],
        }
    )

    result = build_hybrid_forecast(candidate)

    assert result.state == ForecastState.INSUFFICIENT_EVIDENCE
    assert result.final_p50_units == 0
    assert result.final_p90_units == 0
    assert result.confidence_score == 0
    assert "NO_QUANTITATIVE_SOURCE" in result.anomaly_flags
