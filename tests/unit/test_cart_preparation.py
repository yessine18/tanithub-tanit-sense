"""Deterministic replenishment and draft-cart preparation tests."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from tanit_sense.agents.tools import ForecastState, HybridForecastEvidence, StoreCandidateContext
from tanit_sense.domain.cart_preparation import (
    CartPreparationBlocker,
    ConstraintCheckStatus,
    prepare_cart,
)
from tanit_sense.domain.contracts import CartLineDecision, CartProposalState

NOW = datetime(2026, 11, 26, 10, tzinfo=UTC)


def _candidate(**updates: object) -> StoreCandidateContext:
    tenant_id = updates.pop("tenant_id", uuid4())
    base = StoreCandidateContext(
        tenant_id=tenant_id,
        store_id=tenant_id,
        sku_bcu="SKU-1",
        product_title="Test product",
        current_date=date(2026, 11, 26),
        platform_forecast_p50_units=36,
        platform_forecast_p90_units=54,
        platform_horizon_days=14,
        platform_model_version="platform-v1",
        platform_confidence_score=0.62,
        current_on_hand=12,
        in_transit_units=6,
        committed_units=4,
        mean_lead_time_days=3,
        std_lead_time_days=0.75,
        carton_pack_qty=6,
        min_order_qty=12,
        unit_retail_price_tnd=49.9,
        wholesale_price_tnd=24.5,
        monthly_budget_remaining_tnd=1000,
        supplier_available_stock=240,
        supplier_valid_on=date(2026, 11, 26),
        storage_capacity_units=100,
        accepted_delivery_days=[7],
    )
    return base.model_copy(update=updates)


def _forecast(candidate: StoreCandidateContext, *, confidence: float = 0.62):
    return HybridForecastEvidence(
        tenant_id=candidate.tenant_id,
        store_id=candidate.store_id,
        sku_bcu=candidate.sku_bcu,
        state=ForecastState.COLD_START,
        horizon_days=14,
        platform_adjustment_units=0,
        final_p50_units=36,
        final_p90_units=54,
        confidence_score=confidence,
        platform_model_version="platform-v1",
    )


def _prepare(candidate: StoreCandidateContext, *, confidence: float = 0.62):
    return prepare_cart(
        candidate=candidate,
        forecast=_forecast(candidate, confidence=confidence),
        source_references=["platform:test", "supplier:test", "operational:test"],
        created_at=NOW,
        minimum_confidence=0.60,
        service_level_z=1.645,
    )


def test_prepares_draft_cart_without_approval_or_purchase_authority() -> None:
    outcome = _prepare(_candidate())

    assert outcome.cart_prepared is True
    assert outcome.blockers == []
    assert outcome.purchasing_authorized is False
    assert outcome.replenishment.recommended_quantity == 12
    assert outcome.replenishment.total_landed_procurement_cost == 302.82
    assert outcome.proposal is not None
    assert outcome.proposal.state == CartProposalState.DRAFT
    line = outcome.proposal.lines[0]
    assert line.proposed_quantity == 12
    assert line.decision == CartLineDecision.PENDING
    assert line.approved_quantity is None
    assert line.evidence_references == [
        "platform:test",
        "supplier:test",
        "operational:test",
    ]
    assert all(check.status == ConstraintCheckStatus.PASS for check in outcome.checks)


@pytest.mark.parametrize(
    ("updates", "confidence", "blocker"),
    [
        ({"supplier_available_stock": 6}, 0.62, CartPreparationBlocker.SUPPLIER_STOCK_INSUFFICIENT),
        (
            {"supplier_valid_on": date(2026, 11, 25)},
            0.62,
            CartPreparationBlocker.SUPPLIER_SNAPSHOT_STALE,
        ),
        ({"monthly_budget_remaining_tnd": 100}, 0.62, CartPreparationBlocker.BUDGET_EXCEEDED),
        ({"storage_capacity_units": 20}, 0.62, CartPreparationBlocker.STORAGE_CAPACITY_EXCEEDED),
        ({"accepted_delivery_days": [1]}, 0.62, CartPreparationBlocker.DELIVERY_DAY_NOT_ACCEPTED),
        ({}, 0.40, CartPreparationBlocker.LOW_CONFIDENCE),
    ],
)
def test_hard_constraint_failures_block_cart(
    updates: dict[str, object],
    confidence: float,
    blocker: CartPreparationBlocker,
) -> None:
    outcome = _prepare(_candidate(**updates), confidence=confidence)

    assert outcome.cart_prepared is False
    assert outcome.proposal is None
    assert blocker in outcome.blockers
    assert outcome.purchasing_authorized is False


def test_missing_optional_manager_constraints_are_visible_warnings() -> None:
    outcome = _prepare(
        _candidate(
            monthly_budget_remaining_tnd=None,
            storage_capacity_units=None,
            accepted_delivery_days=[],
        )
    )

    assert outcome.cart_prepared is True
    assert outcome.proposal is not None
    warning_checks = [
        check for check in outcome.checks if check.status == ConstraintCheckStatus.WARNING
    ]
    assert {check.code for check in warning_checks} == {
        "BUDGET",
        "STORAGE_CAPACITY",
        "DELIVERY_DAY",
    }
    assert outcome.proposal.lines[0].constraint_warnings == [
        check.message for check in warning_checks
    ]


def test_stock_sufficient_result_does_not_prepare_cart() -> None:
    outcome = _prepare(_candidate(current_on_hand=100))

    assert outcome.replenishment.is_restock_needed is False
    assert outcome.cart_prepared is False
    assert CartPreparationBlocker.STOCK_SUFFICIENT in outcome.blockers
