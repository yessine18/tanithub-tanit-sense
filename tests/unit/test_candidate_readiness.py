"""Governed evidence-to-candidate readiness tests."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest

from tanit_sense.agents.tools import BIForecastResult, ForecastGrain
from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.candidate_readiness import (
    CandidateBlocker,
    CandidateMappingBoundaryError,
    CandidateReadinessState,
    OperationalSnapshot,
    PlatformQuantitativeMode,
    PlatformQuantitativeOutput,
    build_candidate_readiness,
)
from tanit_sense.domain.evidence_assembly import StoreEvidenceInputs, assemble_store_evidence
from tanit_sense.domain.orchestration_entry import (
    StoreWorkflowRequestType,
    StoreWorkflowScope,
    StoreWorkflowTargetType,
    build_store_workflow_entry,
)
from tanit_sense.domain.store_agent import build_store_agent_context
from tanit_sense.forecasting.hybrid import build_hybrid_forecast
from tanit_sense.ingestion.contracts import (
    OperationalConstraints,
    StoreLifecycleState,
    StoreProfileRecord,
    SupplierCatalogRecord,
)


def _base(*, include_bi: bool = True, duplicate_bi: bool = False):
    tenant_id = uuid4()
    now = datetime(2026, 11, 25, 9, tzinfo=UTC)
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Candidate store",
        country_code="TN",
        region="Tunis",
        catchment_area="Urban",
        store_format="FASHION",
        lifecycle_state=StoreLifecycleState.COLD_START,
        updated_at=now,
    )
    context = build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_ADMIN,
        subscription_tier=SubscriptionTier.PREMIUM,
        built_at=now,
    )
    scope = StoreWorkflowScope(
        request_type=StoreWorkflowRequestType.FORECAST,
        target_type=StoreWorkflowTargetType.SKU,
        target_id="SKU-1",
        horizon_days=14,
    )
    entry = build_store_workflow_entry(context=context, scope=scope, created_at=now)
    bi = BIForecastResult(
        tenant_id=tenant_id,
        store_id=tenant_id,
        grain=ForecastGrain.STORE_SKU,
        sku_bcu="SKU-1",
        horizon_days=14,
        generated_at=now,
        data_cutoff=now.date(),
        valid_until=now.date() + timedelta(days=14),
        model_version="bi-v1",
        p50_units=40,
        p90_units=60,
        confidence_score=0.8,
        confidence_definition="Test confidence",
        feature_families={"seasonality"},
    )
    supplier = SupplierCatalogRecord(
        tenant_id=tenant_id,
        supplier_id=uuid4(),
        sku_bcu="SKU-1",
        carton_pack_qty=6,
        min_order_qty=12,
        base_wholesale_price_tnd=20,
        available_stock=200,
        delivery_lead_days=3,
        valid_on=now.date(),
    )
    inputs = StoreEvidenceInputs(
        bi_results=([bi, bi.model_copy(update={"forecast_id": uuid4()})] if duplicate_bi else [bi])
        if include_bi
        else [],
        supplier_constraints=[supplier],
    )
    bundle = assemble_store_evidence(
        context=context,
        entry=entry,
        inputs=inputs,
        assembled_at=now,
    )
    operational = OperationalSnapshot(
        tenant_id=tenant_id,
        store_id=tenant_id,
        sku_bcu="SKU-1",
        product_title="Test product",
        current_on_hand=5,
        in_transit_units=2,
        committed_units=1,
        unit_retail_price_tnd=40,
        std_lead_time_days=0.5,
        monthly_budget_remaining_tnd=5000,
        captured_at=now,
        source_system="TANITHUB",
        source_version="test-v1",
        provenance_ref="operational:test:1",
    )
    return bundle, operational, now


def test_bi_evidence_maps_to_candidate_without_preferences_as_demand() -> None:
    bundle, operational, now = _base()
    result = build_candidate_readiness(
        bundle=bundle,
        target_type=StoreWorkflowTargetType.SKU,
        target_id="SKU-1",
        requested_horizon_days=14,
        operational=operational,
        platform_output=None,
        evaluated_at=now,
        operational_constraints=OperationalConstraints(
            storage_capacity_units=100,
            accepted_delivery_days=[7],
        ),
    )
    assert result.state == CandidateReadinessState.READY
    assert result.candidate is not None
    assert result.candidate.bi_forecast is not None
    assert result.candidate.current_on_hand == 5
    assert result.candidate.min_order_qty == 12
    assert result.candidate.supplier_available_stock == 200
    assert result.candidate.supplier_valid_on == now.date()
    assert result.candidate.storage_capacity_units == 100
    assert result.candidate.accepted_delivery_days == [7]
    assert "manager_preferences" not in type(result.candidate).model_fields


def test_missing_quantitative_source_blocks_without_zero_fallback() -> None:
    bundle, operational, now = _base(include_bi=False)
    result = build_candidate_readiness(
        bundle=bundle,
        target_type=StoreWorkflowTargetType.SKU,
        target_id="SKU-1",
        requested_horizon_days=14,
        operational=operational,
        platform_output=None,
        evaluated_at=now,
    )
    assert result.state == CandidateReadinessState.BLOCKED
    assert CandidateBlocker.NO_QUANTITATIVE_SOURCE in result.blockers
    assert result.candidate is None


def test_standalone_platform_model_creates_explicit_cold_start_candidate() -> None:
    bundle, operational, now = _base(include_bi=False)
    platform = PlatformQuantitativeOutput(
        tenant_id=bundle.tenant_id,
        store_id=bundle.store_id,
        sku_bcu="SKU-1",
        mode=PlatformQuantitativeMode.STANDALONE_FORECAST,
        horizon_days=14,
        forecast_p50_units=25,
        forecast_p90_units=40,
        confidence_score=0.6,
        model_version="platform-v1",
        generated_at=now,
        valid_until=now.date() + timedelta(days=14),
        provenance_ref="platform:test:1",
    )
    result = build_candidate_readiness(
        bundle=bundle,
        target_type=StoreWorkflowTargetType.SKU,
        target_id="SKU-1",
        requested_horizon_days=14,
        operational=operational,
        platform_output=platform,
        evaluated_at=now,
    )
    assert result.candidate is not None
    forecast = build_hybrid_forecast(result.candidate)
    assert forecast.horizon_days == 14
    assert forecast.final_p50_units == 25
    assert forecast.final_p90_units == 40


def test_ambiguous_bi_and_stale_platform_fail_closed() -> None:
    bundle, operational, now = _base(duplicate_bi=True)
    ambiguous = build_candidate_readiness(
        bundle=bundle,
        target_type=StoreWorkflowTargetType.SKU,
        target_id="SKU-1",
        requested_horizon_days=14,
        operational=operational,
        platform_output=None,
        evaluated_at=now,
    )
    assert CandidateBlocker.AMBIGUOUS_BI_RESULT in ambiguous.blockers

    no_bi_bundle, no_bi_operational, _ = _base(include_bi=False)
    stale = PlatformQuantitativeOutput(
        tenant_id=no_bi_bundle.tenant_id,
        store_id=no_bi_bundle.store_id,
        sku_bcu="SKU-1",
        mode=PlatformQuantitativeMode.STANDALONE_FORECAST,
        horizon_days=14,
        forecast_p50_units=10,
        forecast_p90_units=20,
        confidence_score=0.5,
        model_version="platform-old",
        generated_at=now - timedelta(days=10),
        valid_until=date(2026, 11, 24),
        provenance_ref="platform:stale",
    )
    stale_result = build_candidate_readiness(
        bundle=no_bi_bundle,
        target_type=StoreWorkflowTargetType.SKU,
        target_id="SKU-1",
        requested_horizon_days=14,
        operational=no_bi_operational,
        platform_output=stale,
        evaluated_at=now,
    )
    assert CandidateBlocker.STALE_QUANTITATIVE_SOURCE in stale_result.blockers


def test_cross_tenant_operational_snapshot_is_rejected() -> None:
    bundle, operational, now = _base()
    foreign = operational.model_copy(update={"tenant_id": uuid4()})
    with pytest.raises(CandidateMappingBoundaryError, match="operational snapshot"):
        build_candidate_readiness(
            bundle=bundle,
            target_type=StoreWorkflowTargetType.SKU,
            target_id="SKU-1",
            requested_horizon_days=14,
            operational=foreign,
            platform_output=None,
            evaluated_at=now,
        )
