from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import httpx
import pytest

from tanit_sense.agents.dgx_client import DGXInferenceClient
from tanit_sense.agents.orchestrator import RestockOrchestrator
from tanit_sense.agents.tools import BIForecastResult, ForecastDriver, StoreCandidateContext
from tanit_sense.api.auth import AuthenticatedPrincipal
from tanit_sense.api.v1.approval import (
    HITLAction,
    HITLDecisionRequest,
    RejectionReasonCode,
    process_hitl_decision,
)
from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier


def _candidate(*, with_bi: bool = True) -> StoreCandidateContext:
    tenant_id, store_id = uuid4(), uuid4()
    bi = None
    if with_bi:
        bi = BIForecastResult(
            tenant_id=tenant_id,
            store_id=store_id,
            sku_bcu="SKU-1",
            horizon_days=7,
            generated_at=datetime(2026, 11, 19, tzinfo=UTC),
            data_cutoff=date(2026, 11, 18),
            valid_until=date(2026, 11, 22),
            model_version="bi-1",
            p50_units=70,
            p90_units=90,
            confidence_score=0.82,
            confidence_definition="BI offline calibration score",
            feature_families={"sales_history", "seasonality"},
        )
    return StoreCandidateContext(
        tenant_id=tenant_id,
        store_id=store_id,
        sku_bcu="SKU-1",
        product_title="Summer dress",
        current_date=date(2026, 11, 19),
        bi_forecast=bi,
        platform_adjustment_units=5,
        platform_model_version="platform-1",
        platform_confidence_score=0.78,
        drivers=[
            ForecastDriver(feature="local trend", contribution_units=5, evidence_ref="trend:1")
        ],
        current_on_hand=1,
        mean_lead_time_days=3,
        carton_pack_qty=6,
        min_order_qty=12,
        unit_retail_price_tnd=40,
        wholesale_price_tnd=20,
        monthly_budget_remaining_tnd=10000,
    )


@pytest.mark.asyncio
async def test_hybrid_orchestrator_and_insufficient_evidence() -> None:
    offline = DGXInferenceClient(
        base_url="http://10.100.0.2:8000/v1",
        http_client=httpx.AsyncClient(
            transport=httpx.MockTransport(lambda _request: httpx.Response(503))
        ),
    )
    orchestrator = RestockOrchestrator(dgx_client=offline)
    card = await orchestrator.run(_candidate())
    assert card.status == "PENDING_APPROVAL"
    assert card.forecast.bi_baseline_p50_units == 70
    assert card.forecast.final_p50_units == 75
    assert card.replenishment.recommended_quantity % 6 == 0
    assert card.used_dgx_llm is False

    no_evidence = await orchestrator.run(_candidate(with_bi=False))
    assert no_evidence.status == "INSUFFICIENT_EVIDENCE"
    assert no_evidence.replenishment.recommended_quantity == 0


@pytest.mark.asyncio
async def test_human_reject_and_snooze_never_submit_orders() -> None:
    principal = AuthenticatedPrincipal(
        user_id=uuid4(),
        tenant_id=uuid4(),
        role=PlatformRole.TENANT_PURCHASER,
        subscription_tier=SubscriptionTier.PREMIUM,
    )
    recommendation_id, store_id = uuid4(), uuid4()
    rejected = await process_hitl_decision(
        recommendation_id=recommendation_id,
        principal=principal,
        request=HITLDecisionRequest(
            store_id=store_id,
            sku_bcu="SKU-1",
            batch_date=date(2026, 11, 19),
            action=HITLAction.REJECT,
            recommended_quantity=12,
            expected_unit_price_tnd=20,
            rejection_reason_code=RejectionReasonCode.OVERSTOCK_RISK,
        ),
        b2b_client=None,
        secret_key="secret",
    )
    assert rejected.status == "REJECTED"

    now = datetime(2026, 11, 19, tzinfo=UTC)
    snoozed = await process_hitl_decision(
        recommendation_id=recommendation_id,
        principal=principal,
        request=HITLDecisionRequest(
            store_id=store_id,
            sku_bcu="SKU-1",
            batch_date=date(2026, 11, 19),
            action=HITLAction.SNOOZE_48H,
            recommended_quantity=12,
            expected_unit_price_tnd=20,
        ),
        b2b_client=None,
        secret_key="secret",
        now_utc=now,
    )
    assert snoozed.snoozed_until == now + timedelta(hours=48)
