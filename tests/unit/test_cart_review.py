from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.domain.cart_review import review_cart_line, validate_cart_ready_for_approval
from tanit_sense.domain.contracts import (
    CartDecisionReasonCode,
    CartLineContract,
    CartLineDecision,
)

NOW = datetime(2026, 11, 23, 12, tzinfo=UTC)


def _line() -> CartLineContract:
    return CartLineContract(
        recommendation_id=uuid4(),
        sku_bcu="SKU-CART",
        original_recommended_quantity=12,
        proposed_quantity=12,
        carton_pack_quantity=6,
        minimum_order_quantity=12,
        unit_cost_tnd=20,
        confidence_score=0.78,
        evidence_references=["forecast:simulated"],
    )


def test_quantity_override_preserves_original_and_appends_audit_event() -> None:
    actor = uuid4()
    reviewed = review_cart_line(
        _line(),
        decision=CartLineDecision.OVERRIDDEN,
        actor_user_id=actor,
        occurred_at=NOW,
        quantity=18,
        reason_code=CartDecisionReasonCode.LOCAL_STORE_KNOWLEDGE,
        manager_comment="Local event expected",
        simulated_only=True,
    )

    assert reviewed.original_recommended_quantity == 12
    assert reviewed.proposed_quantity == 18
    assert reviewed.approved_quantity == 18
    assert reviewed.decision == CartLineDecision.OVERRIDDEN
    assert reviewed.review_history[-1].actor_user_id == actor
    assert reviewed.review_history[-1].simulated_only is True


def test_override_rejects_missing_reason_and_invalid_pack_quantity() -> None:
    with pytest.raises(ValueError, match="reason code"):
        review_cart_line(
            _line(),
            decision=CartLineDecision.OVERRIDDEN,
            actor_user_id=uuid4(),
            occurred_at=NOW,
            quantity=18,
        )

    with pytest.raises(ValidationError, match="carton pack multiple"):
        review_cart_line(
            _line(),
            decision=CartLineDecision.OVERRIDDEN,
            actor_user_id=uuid4(),
            occurred_at=NOW,
            quantity=17,
            reason_code=CartDecisionReasonCode.LOCAL_STORE_KNOWLEDGE,
        )


def test_rejected_line_keeps_original_but_approves_zero() -> None:
    reviewed = review_cart_line(
        _line(),
        decision=CartLineDecision.REJECTED,
        actor_user_id=uuid4(),
        occurred_at=NOW,
        reason_code=CartDecisionReasonCode.OVERSTOCK_RISK,
        simulated_only=True,
    )

    assert reviewed.original_recommended_quantity == 12
    assert reviewed.proposed_quantity == 12
    assert reviewed.approved_quantity == 0
    assert reviewed.review_history[-1].resulting_quantity == 0


def test_final_approval_gate_requires_every_line_and_one_active_line() -> None:
    pending = _line()
    with pytest.raises(ValueError, match="all cart lines"):
        validate_cart_ready_for_approval([pending])

    rejected = review_cart_line(
        pending,
        decision=CartLineDecision.REJECTED,
        actor_user_id=uuid4(),
        occurred_at=NOW,
        reason_code=CartDecisionReasonCode.OVERSTOCK_RISK,
    )
    with pytest.raises(ValueError, match="at least one"):
        validate_cart_ready_for_approval([rejected])

    accepted = review_cart_line(
        _line(),
        decision=CartLineDecision.ACCEPTED,
        actor_user_id=uuid4(),
        occurred_at=NOW,
    )
    validate_cart_ready_for_approval([accepted, rejected])
