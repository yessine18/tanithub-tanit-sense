"""Deterministic BI/platform forecast fusion and XAI evidence construction."""

from __future__ import annotations

from tanit_sense.agents.tools import (
    EvidenceOverlapPolicy,
    ForecastDriver,
    ForecastState,
    HybridForecastEvidence,
    StoreCandidateContext,
)


def _append_once(values: list[str], value: str) -> None:
    if value not in values:
        values.append(value)


def _select_drivers(
    candidate: StoreCandidateContext,
    limitations: list[str],
    anomaly_flags: list[str],
) -> tuple[list[ForecastDriver], float]:
    """Return disclosed drivers and the contribution excluded for BI overlap."""

    bi = candidate.bi_forecast
    if bi is None:
        return list(candidate.drivers), 0.0

    bi_families = {family.casefold() for family in bi.feature_families}
    included: list[ForecastDriver] = []
    excluded_units = 0.0

    for driver in candidate.drivers:
        if driver.feature_family is None:
            included.append(driver)
            _append_once(
                limitations,
                "Platform driver feature family is undisclosed; overlap could not be verified",
            )
            _append_once(anomaly_flags, "FEATURE_FAMILY_UNDISCLOSED")
            continue

        overlaps = driver.feature_family.casefold() in bi_families
        if overlaps and driver.overlap_policy == EvidenceOverlapPolicy.EXCLUDE_IF_BI_USED:
            excluded_units += driver.contribution_units
            _append_once(
                limitations,
                f"Platform driver '{driver.feature}' was excluded because BI already uses "
                f"feature family '{driver.feature_family}'",
            )
            _append_once(anomaly_flags, "FEATURE_OVERLAP_EXCLUDED")
            continue

        included.append(driver)

    return included, excluded_units


def build_hybrid_forecast(candidate: StoreCandidateContext) -> HybridForecastEvidence:
    """Build one auditable forecast without generative numerical reasoning."""

    bi = candidate.bi_forecast
    limitations = list(candidate.limitations)
    anomaly_flags: list[str] = []

    if bi is not None and bi.data_cutoff > candidate.current_date:
        raise ValueError("BI result data_cutoff cannot be in the future")

    if candidate.evidence_conflict:
        state = ForecastState.CONFLICTING_EVIDENCE
        _append_once(anomaly_flags, "EVIDENCE_CONFLICT")
    elif bi is not None and candidate.current_date > bi.valid_until:
        state = ForecastState.STALE
        _append_once(limitations, "BI result is past its declared validity window")
        _append_once(anomaly_flags, "BI_STALE")
    elif bi is None and candidate.platform_forecast_p50_units is None:
        state = ForecastState.INSUFFICIENT_EVIDENCE
        _append_once(limitations, "No BI result or approved platform forecast is available")
        _append_once(anomaly_flags, "NO_QUANTITATIVE_SOURCE")
    elif bi is None or bi.cold_start:
        state = ForecastState.COLD_START
        _append_once(anomaly_flags, "COLD_START")
        if bi is None:
            _append_once(anomaly_flags, "BI_MISSING")
            _append_once(limitations, "BI result is unavailable; using approved platform forecast")
    else:
        state = ForecastState.READY

    drivers, excluded_units = _select_drivers(candidate, limitations, anomaly_flags)
    horizon_days = bi.horizon_days if bi is not None else candidate.platform_horizon_days or 7
    baseline_p50 = bi.p50_units if bi is not None else None
    baseline_p90 = bi.p90_units if bi is not None else None

    if bi is None and candidate.platform_forecast_p50_units is not None:
        final_p50 = candidate.platform_forecast_p50_units
        final_p90 = candidate.platform_forecast_p90_units or final_p50
        adjustment = final_p50
    elif bi is not None:
        adjustment = candidate.platform_adjustment_units - excluded_units
        final_p50 = max(0.0, bi.p50_units + adjustment)
        final_p90 = max(final_p50, bi.p90_units + adjustment)
    else:
        adjustment = 0.0
        final_p50 = 0.0
        final_p90 = 0.0

    confidence_values = [
        value
        for value in (
            bi.confidence_score if bi is not None else None,
            candidate.platform_confidence_score,
        )
        if value is not None
    ]
    confidence = min(confidence_values) if confidence_values else 0.0

    return HybridForecastEvidence(
        tenant_id=candidate.tenant_id,
        store_id=candidate.store_id,
        sku_bcu=candidate.sku_bcu,
        state=state,
        horizon_days=horizon_days,
        bi_baseline_p50_units=baseline_p50,
        bi_baseline_p90_units=baseline_p90,
        platform_adjustment_units=adjustment,
        final_p50_units=final_p50,
        final_p90_units=final_p90,
        confidence_score=confidence,
        bi_model_version=bi.model_version if bi is not None else None,
        platform_model_version=candidate.platform_model_version,
        data_cutoff=bi.data_cutoff if bi is not None else candidate.current_date,
        drivers=drivers,
        anomaly_flags=anomaly_flags,
        source_versions={
            key: value
            for key, value in {
                "bi_model": bi.model_version if bi is not None else None,
                "platform_model": candidate.platform_model_version,
            }.items()
            if value is not None
        },
        limitations=limitations,
        market_evidence=candidate.market_evidence,
    )
