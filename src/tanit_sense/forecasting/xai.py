"""Deterministic XAI packaging for manager-facing and bounded LLM explanations."""

from __future__ import annotations

from tanit_sense.agents.tools import HybridForecastEvidence, XAIExplanationEvidence


def build_xai_evidence(forecast: HybridForecastEvidence) -> XAIExplanationEvidence:
    """Convert governed forecast evidence into a read-only explanation artifact."""

    if forecast.bi_baseline_p50_units is None:
        source_summary = "Approved platform forecast; BI baseline unavailable"
    elif forecast.platform_model_version is None or forecast.platform_adjustment_units == 0:
        source_summary = "Governed BI baseline with no included platform adjustment"
    else:
        source_summary = "Governed BI baseline plus deterministic platform adjustment"

    positive = sorted(
        (driver for driver in forecast.drivers if driver.contribution_units > 0),
        key=lambda driver: driver.contribution_units,
        reverse=True,
    )
    opposing = sorted(
        (driver for driver in forecast.drivers if driver.contribution_units < 0),
        key=lambda driver: driver.contribution_units,
    )
    evidence_references = list(
        dict.fromkeys(driver.evidence_ref for driver in [*positive, *opposing])
    )

    return XAIExplanationEvidence(
        tenant_id=forecast.tenant_id,
        store_id=forecast.store_id,
        sku_bcu=forecast.sku_bcu,
        state=forecast.state,
        source_summary=source_summary,
        horizon_days=forecast.horizon_days,
        interval_low_units=forecast.final_p50_units,
        interval_high_units=forecast.final_p90_units,
        confidence_score=forecast.confidence_score,
        data_cutoff=forecast.data_cutoff,
        positive_drivers=positive,
        opposing_drivers=opposing,
        anomaly_flags=list(forecast.anomaly_flags),
        evidence_references=evidence_references,
        source_versions=dict(forecast.source_versions),
        limitations=list(forecast.limitations),
        market_evidence=list(forecast.market_evidence),
    )
