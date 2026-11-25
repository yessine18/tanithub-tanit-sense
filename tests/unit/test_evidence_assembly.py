"""Tenant-safe evidence assembly tests."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest

from tanit_sense.agents.tools import BIForecastResult, ForecastGrain
from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.evidence_assembly import (
    EvidenceAssemblyBoundaryError,
    EvidenceAssemblyState,
    StoreEvidenceInputs,
    assemble_store_evidence,
)
from tanit_sense.domain.orchestration_entry import (
    StoreWorkflowRequestType,
    StoreWorkflowScope,
    StoreWorkflowTargetType,
    build_store_workflow_entry,
)
from tanit_sense.domain.store_agent import build_store_agent_context
from tanit_sense.ingestion.contracts import (
    EvidenceDirection,
    ExternalMarketEvidenceRecord,
    PlatformSignalRecord,
    StoreLifecycleState,
    StoreProfileRecord,
    SupplierCatalogRecord,
)


def _workflow(lifecycle: StoreLifecycleState = StoreLifecycleState.ACTIVE):
    tenant_id = uuid4()
    now = datetime.now(UTC)
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Evidence store",
        country_code="TN",
        region="Tunis",
        catchment_area="Urban",
        store_format="FASHION",
        lifecycle_state=lifecycle,
        updated_at=now,
    )
    context = build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_VIEWER,
        subscription_tier=SubscriptionTier.PREMIUM,
        built_at=now,
    )
    entry = build_store_workflow_entry(
        context=context,
        scope=StoreWorkflowScope(
            request_type=StoreWorkflowRequestType.FORECAST,
            target_type=StoreWorkflowTargetType.SKU,
            target_id="SKU-1",
            horizon_days=14,
        ),
        created_at=now,
    )
    return context, entry, now


def _bi(tenant_id, now: datetime) -> BIForecastResult:
    return BIForecastResult(
        tenant_id=tenant_id,
        store_id=tenant_id,
        grain=ForecastGrain.STORE_SKU,
        sku_bcu="SKU-1",
        horizon_days=14,
        generated_at=now,
        data_cutoff=now.date(),
        valid_until=now.date() + timedelta(days=14),
        model_version="bi-test-v1",
        p50_units=20,
        p90_units=30,
        confidence_score=0.7,
        confidence_definition="Test confidence",
        feature_families={"seasonality"},
    )


def _platform(tenant_id, now: datetime) -> PlatformSignalRecord:
    return PlatformSignalRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        sku_bcu="SKU-1",
        signal_name="product_views",
        numeric_value=25,
        unit="views",
        event_at=now,
        observed_at=now,
        source_system="TANITHUB",
        source_version="v1",
        provenance_ref="signal:test:1",
    )


def _external(now: datetime) -> ExternalMarketEvidenceRecord:
    return ExternalMarketEvidenceRecord(
        geo_zone="Tunis",
        entity_type="SKU",
        entity_id="SKU-1",
        evidence_type="WEB_TREND",
        feature_family="web_trends",
        direction=EvidenceDirection.POSITIVE,
        normalized_score=0.4,
        confidence_score=0.8,
        observed_at=now,
        valid_from=now - timedelta(hours=1),
        expires_at=now + timedelta(hours=12),
        source_uri="https://example.invalid/test",
        source_version="test-v1",
        provenance_ref="external:test:1",
    )


def _supplier(tenant_id) -> SupplierCatalogRecord:
    return SupplierCatalogRecord(
        tenant_id=tenant_id,
        supplier_id=uuid4(),
        sku_bcu="SKU-1",
        carton_pack_qty=6,
        min_order_qty=12,
        base_wholesale_price_tnd=10,
        available_stock=100,
        delivery_lead_days=3,
        valid_on=date.today(),
    )


def test_collects_same_tenant_evidence_without_claiming_forecast_readiness() -> None:
    context, entry, now = _workflow()
    bundle = assemble_store_evidence(
        context=context,
        entry=entry,
        inputs=StoreEvidenceInputs(
            bi_results=[_bi(context.tenant_id, now)],
            platform_signals=[_platform(context.tenant_id, now)],
            external_evidence=[_external(now)],
            supplier_constraints=[_supplier(context.tenant_id)],
        ),
        assembled_at=now,
    )
    assert bundle.state == EvidenceAssemblyState.COLLECTED
    assert bundle.source_counts.model_dump() == {
        "contract_version": "1.0",
        "bi_results": 1,
        "platform_signals": 1,
        "external_evidence": 1,
        "supplier_constraints": 1,
    }
    assert bundle.forecast_execution_ready is False


def test_missing_inputs_are_explicit_and_never_fabricated() -> None:
    context, entry, now = _workflow(StoreLifecycleState.COLD_START)
    bundle = assemble_store_evidence(
        context=context,
        entry=entry,
        inputs=StoreEvidenceInputs(),
        assembled_at=now,
    )
    assert bundle.state == EvidenceAssemblyState.EMPTY
    assert bundle.bi_results == []
    assert bundle.platform_signals == []
    assert "No governed evidence" in bundle.limitations[0]


@pytest.mark.parametrize("family", ["bi", "platform", "external", "supplier"])
def test_rejects_cross_tenant_records(family: str) -> None:
    context, entry, now = _workflow()
    foreign_tenant = uuid4()
    values = {
        "bi_results": [_bi(foreign_tenant, now)] if family == "bi" else [],
        "platform_signals": ([_platform(foreign_tenant, now)] if family == "platform" else []),
        "external_evidence": (
            [_external(now).model_copy(update={"tenant_id": foreign_tenant})]
            if family == "external"
            else []
        ),
        "supplier_constraints": ([_supplier(foreign_tenant)] if family == "supplier" else []),
    }
    with pytest.raises(EvidenceAssemblyBoundaryError, match="cross-"):
        assemble_store_evidence(
            context=context,
            entry=entry,
            inputs=StoreEvidenceInputs(**values),
            assembled_at=now,
        )


def test_rejects_wrong_target_and_blocks_inactive_workflow() -> None:
    context, entry, now = _workflow()
    wrong = _platform(context.tenant_id, now).model_copy(update={"sku_bcu": "SKU-2"})
    with pytest.raises(EvidenceAssemblyBoundaryError, match="workflow target"):
        assemble_store_evidence(
            context=context,
            entry=entry,
            inputs=StoreEvidenceInputs(platform_signals=[wrong]),
            assembled_at=now,
        )

    inactive_context, inactive_entry, inactive_now = _workflow(StoreLifecycleState.INACTIVE)
    blocked = assemble_store_evidence(
        context=inactive_context,
        entry=inactive_entry,
        inputs=StoreEvidenceInputs(),
        assembled_at=inactive_now,
    )
    assert blocked.state == EvidenceAssemblyState.BLOCKED
