"""Development-only operational and supplier POC adapter tests."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from tanit_sense.application.workflow_execution import WorkflowExecutionUnavailable
from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.orchestration_entry import (
    StoreWorkflowRequestType,
    StoreWorkflowScope,
    StoreWorkflowTargetType,
)
from tanit_sense.domain.store_agent import build_store_agent_context
from tanit_sense.ingestion.contracts import StoreLifecycleState, StoreProfileRecord
from tanit_sense.simulation.poc_workflow_inputs import (
    LocalPOCWorkflowInputProvider,
    load_poc_workflow_input_fixture,
)


def _context():
    tenant_id = uuid4()
    now = datetime.now(UTC)
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=tenant_id,
        name="Local POC store",
        country_code="TN",
        region="Tunis",
        catchment_area="Urban",
        store_format="FASHION",
        lifecycle_state=StoreLifecycleState.COLD_START,
        updated_at=now,
    )
    return build_store_agent_context(
        profile=profile,
        authenticated_tenant_id=tenant_id,
        actor_user_id=uuid4(),
        actor_role=PlatformRole.TENANT_ADMIN,
        subscription_tier=SubscriptionTier.PREMIUM,
        built_at=now,
    )


def _scope(sku: str = "POC-SKU-001") -> StoreWorkflowScope:
    return StoreWorkflowScope(
        request_type=StoreWorkflowRequestType.FORECAST,
        target_type=StoreWorkflowTargetType.SKU,
        target_id=sku,
        horizon_days=14,
    )


def test_fixture_is_explicitly_synthetic_and_not_accuracy_evidence() -> None:
    fixture = load_poc_workflow_input_fixture()
    assert fixture.synthetic_only is True
    assert fixture.accuracy_claims_permitted is False
    assert {item.sku_bcu for item in fixture.items} == {"POC-SKU-001"}


@pytest.mark.asyncio
async def test_local_provider_scopes_fixture_to_authenticated_store() -> None:
    context = _context()
    provider = LocalPOCWorkflowInputProvider(environment="development", enabled=True)
    supplied = await provider.collect(context=context, scope=_scope())

    assert supplied.operational is not None
    assert supplied.operational.tenant_id == context.tenant_id
    assert supplied.operational.store_id == context.store_id
    assert supplied.operational.source_system == "TANIT_SENSE_POC_FIXTURE"
    assert supplied.operational.provenance_ref.startswith("poc-fixture:")
    assert len(supplied.evidence.supplier_constraints) == 1
    assert supplied.evidence.supplier_constraints[0].tenant_id == context.tenant_id
    assert supplied.evidence.bi_results == []
    assert supplied.platform_output is None


@pytest.mark.asyncio
async def test_provider_fails_closed_outside_development_or_for_unknown_sku() -> None:
    context = _context()
    with pytest.raises(WorkflowExecutionUnavailable, match="disabled"):
        await LocalPOCWorkflowInputProvider(environment="production", enabled=True).collect(
            context=context,
            scope=_scope(),
        )
    with pytest.raises(WorkflowExecutionUnavailable, match="No packaged POC input"):
        await LocalPOCWorkflowInputProvider(environment="development", enabled=True).collect(
            context=context,
            scope=_scope("UNKNOWN-SKU"),
        )
