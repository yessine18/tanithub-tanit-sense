from __future__ import annotations

import json
from datetime import date
from uuid import uuid4

import httpx
import pytest

from tanit_sense.agents.dgx_client import DGXInferenceClient
from tanit_sense.agents.prompt_templates import (
    NarrativeOutput,
    narrative_uses_only_verified_numbers,
)
from tanit_sense.agents.tools import ForecastDriver, ForecastState, HybridForecastEvidence
from tanit_sense.forecasting.xai import build_xai_evidence


def _forecast() -> HybridForecastEvidence:
    return HybridForecastEvidence(
        tenant_id=uuid4(),
        store_id=uuid4(),
        sku_bcu="SKU-XAI",
        state=ForecastState.READY,
        horizon_days=7,
        bi_baseline_p50_units=70,
        bi_baseline_p90_units=90,
        platform_adjustment_units=3,
        final_p50_units=73,
        final_p90_units=93,
        confidence_score=0.78,
        bi_model_version="bi-v1",
        platform_model_version="platform-v1",
        data_cutoff=date(2026, 11, 21),
        drivers=[
            ForecastDriver(
                feature="web trend",
                feature_family="web_trends",
                contribution_units=5,
                evidence_ref="trend:positive",
            ),
            ForecastDriver(
                feature="weather",
                feature_family="weather",
                contribution_units=-2,
                evidence_ref="weather:opposing",
            ),
        ],
        anomaly_flags=["SIMULATED_EVIDENCE"],
        source_versions={"bi_model": "bi-v1", "platform_model": "platform-v1"},
        limitations=["Synthetic workflow evidence"],
    )


def test_xai_package_preserves_quantities_provenance_and_driver_direction() -> None:
    forecast = _forecast()

    xai = build_xai_evidence(forecast)

    assert (xai.tenant_id, xai.store_id, xai.sku_bcu) == (
        forecast.tenant_id,
        forecast.store_id,
        forecast.sku_bcu,
    )
    assert xai.interval_low_units == forecast.final_p50_units
    assert xai.interval_high_units == forecast.final_p90_units
    assert xai.confidence_score == forecast.confidence_score
    assert [driver.feature for driver in xai.positive_drivers] == ["web trend"]
    assert [driver.feature for driver in xai.opposing_drivers] == ["weather"]
    assert xai.evidence_references == ["trend:positive", "weather:opposing"]
    assert xai.source_versions == forecast.source_versions
    assert xai.limitations == forecast.limitations


def test_narrative_number_guard_accepts_verified_values_and_percent_form() -> None:
    facts = {"forecast": 73, "confidence": 0.78, "horizon_days": 7}
    narrative = NarrativeOutput(
        summary="The 7-day forecast is 73 units.",
        key_drivers=["Verified confidence is 78%."],
    )

    assert narrative_uses_only_verified_numbers(narrative, facts) is True


def test_narrative_number_guard_rejects_unverified_values() -> None:
    narrative = NarrativeOutput(
        summary="The forecast is 999 units.",
        key_drivers=["No verified evidence supports that value."],
    )

    assert narrative_uses_only_verified_numbers(narrative, {"forecast": 73}) is False


@pytest.mark.asyncio
async def test_dgx_narrative_with_invented_number_uses_deterministic_fallback() -> None:
    response_content = json.dumps(
        {
            "summary": "Order 999 units.",
            "key_drivers": ["Invented quantity"],
            "risk_note": "",
        }
    )
    transport = httpx.MockTransport(
        lambda _request: httpx.Response(
            200,
            json={"choices": [{"message": {"content": response_content}}]},
        )
    )
    facts = {
        "sku_bcu": "SKU-XAI",
        "product_title": "Test product",
        "forecast_state": "READY",
        "final_p50_units": 73,
        "bi_baseline_p50_units": 70,
        "platform_adjustment_units": 3,
        "confidence_score": 0.78,
        "recommended_quantity": 72,
        "carton_count": 12,
        "unlocked_price_tier": "STANDARD",
    }
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = DGXInferenceClient(
            base_url="http://10.100.0.2:8000/v1",
            http_client=http_client,
        )
        narrative, used_llm = await client.generate_narrative(facts)

    assert used_llm is False
    assert "999" not in narrative.summary
    assert "deterministic fallback" in narrative.risk_note.lower()
