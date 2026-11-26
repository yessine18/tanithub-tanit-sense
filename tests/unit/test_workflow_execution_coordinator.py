"""Server-side workflow execution coordinator and rate-limit tests."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from tanit_sense.agents.tools import BIForecastResult
from tanit_sense.application.workflow_execution import (
    WorkflowExecutionCoordinator,
    WorkflowNumericalInputs,
)
from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.candidate_readiness import OperationalSnapshot
from tanit_sense.domain.evidence_assembly import StoreEvidenceInputs
from tanit_sense.domain.forecast_execution import DeterministicForecastExecutionState
from tanit_sense.domain.orchestration_entry import (
    StoreWorkflowRequestType,
    StoreWorkflowScope,
    StoreWorkflowTargetType,
)
from tanit_sense.domain.store_agent import build_store_agent_context
from tanit_sense.infrastructure.rate_limit import InMemoryWorkflowRateLimiter
from tanit_sense.ingestion.contracts import (
    StoreLifecycleState,
    StoreProfileRecord,
    SupplierCatalogRecord,
)


def _context_and_scope():
    tenant_id = uuid4()
    user_id = uuid4()
    now = datetime.now(UTC)
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Execution store",
        country_code="TN",
        region="Tunis",
        catchment_area="Urban",
        store_format="FASHION",
        lifecycle_state=StoreLifecycleState.ACTIVE,
        updated_at=now,
    )
    context = build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=tenant_id,
        actor_user_id=user_id,
        actor_role=PlatformRole.TENANT_VIEWER,
        subscription_tier=SubscriptionTier.PREMIUM,
        built_at=now,
    )
    scope = StoreWorkflowScope(
        request_type=StoreWorkflowRequestType.FORECAST,
        target_type=StoreWorkflowTargetType.SKU,
        target_id="SKU-1",
        horizon_days=14,
    )
    return context, scope, now


@pytest.mark.asyncio
async def test_coordinator_uses_provider_inputs_and_persists_result() -> None:
    context, scope, now = _context_and_scope()
    bi = BIForecastResult(
        tenant_id=context.tenant_id,
        store_id=context.store_id,
        sku_bcu="SKU-1",
        horizon_days=14,
        generated_at=now,
        data_cutoff=now.date(),
        valid_until=now.date() + timedelta(days=14),
        model_version="bi-v1",
        p50_units=30,
        p90_units=45,
        confidence_score=0.75,
        confidence_definition="Test confidence",
        feature_families={"seasonality"},
    )
    supplier = SupplierCatalogRecord(
        tenant_id=context.tenant_id,
        supplier_id=uuid4(),
        sku_bcu="SKU-1",
        carton_pack_qty=6,
        min_order_qty=12,
        base_wholesale_price_tnd=20,
        available_stock=100,
        delivery_lead_days=3,
        valid_on=now.date(),
    )
    operational = OperationalSnapshot(
        tenant_id=context.tenant_id,
        store_id=context.store_id,
        sku_bcu="SKU-1",
        product_title="Test product",
        current_on_hand=5,
        in_transit_units=0,
        committed_units=0,
        unit_retail_price_tnd=40,
        std_lead_time_days=0.5,
        captured_at=now,
        source_system="TANITHUB",
        source_version="test-v1",
        provenance_ref="operational:test",
    )

    class _Provider:
        async def collect(self, *, context, scope):
            assert context.tenant_id == bi.tenant_id
            assert scope.target_id == "SKU-1"
            return WorkflowNumericalInputs(
                evidence=StoreEvidenceInputs(
                    bi_results=[bi],
                    supplier_constraints=[supplier],
                ),
                operational=operational,
            )

    class _Repository:
        def __init__(self) -> None:
            self.saved = None

        async def save(self, *, tenant_id, result):
            assert tenant_id == context.tenant_id
            self.saved = result
            return result, True

    repository = _Repository()
    result, created = await WorkflowExecutionCoordinator().execute(
        context=context,
        scope=scope,
        input_provider=_Provider(),
        result_repository=repository,
    )
    assert created is True
    assert result.state == DeterministicForecastExecutionState.COMPLETED
    assert repository.saved == result
    assert result.llm_used is False
    assert result.cart_prepared is True
    assert result.cart_preparation is not None
    assert result.cart_preparation.proposal is not None
    assert result.cart_preparation.proposal.lines[0].proposed_quantity > 0
    assert result.purchasing_authorized is False


@pytest.mark.asyncio
async def test_in_memory_rate_limit_is_scoped_by_tenant_and_user() -> None:
    limiter = InMemoryWorkflowRateLimiter(limit=2, window_seconds=60)
    tenant_id, user_id = uuid4(), uuid4()
    first = await limiter.check(tenant_id=tenant_id, user_id=user_id)
    second = await limiter.check(tenant_id=tenant_id, user_id=user_id)
    third = await limiter.check(tenant_id=tenant_id, user_id=user_id)
    another_user = await limiter.check(tenant_id=tenant_id, user_id=uuid4())

    assert first.allowed is True and first.remaining == 1
    assert second.allowed is True and second.remaining == 0
    assert third.allowed is False and third.retry_after_seconds > 0
    assert another_user.allowed is True
