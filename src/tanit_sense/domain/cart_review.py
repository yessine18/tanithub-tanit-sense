"""Deterministic cart-line review transitions with append-only audit evidence."""

from __future__ import annotations

from uuid import UUID

from tanit_sense.domain.contracts import (
    AwareDateTime,
    CartDecisionReasonCode,
    CartLineContract,
    CartLineDecision,
    CartReviewAuditEvent,
)


def review_cart_line(
    line: CartLineContract,
    *,
    decision: CartLineDecision,
    actor_user_id: UUID,
    occurred_at: AwareDateTime,
    quantity: int | None = None,
    reason_code: CartDecisionReasonCode | None = None,
    manager_comment: str = "",
    simulated_only: bool = False,
) -> CartLineContract:
    """Return a reviewed copy while preserving the original recommendation."""

    if decision == CartLineDecision.PENDING:
        raise ValueError("review action cannot transition a line to PENDING")

    resulting_quantity = line.proposed_quantity if quantity is None else quantity
    if decision == CartLineDecision.ACCEPTED:
        if quantity is not None and quantity != line.original_recommended_quantity:
            raise ValueError("accepted lines must keep the original recommended quantity")
        resulting_quantity = line.original_recommended_quantity
        reason_code = None
    elif (
        decision
        in {
            CartLineDecision.OVERRIDDEN,
            CartLineDecision.REJECTED,
            CartLineDecision.REMOVED,
        }
        and reason_code is None
    ):
        raise ValueError("reason code is required for an override, rejection, or removal")

    if decision in {CartLineDecision.REJECTED, CartLineDecision.REMOVED}:
        approved_quantity = 0
    else:
        approved_quantity = resulting_quantity

    event = CartReviewAuditEvent(
        actor_user_id=actor_user_id,
        action=decision,
        occurred_at=occurred_at,
        original_quantity=line.original_recommended_quantity,
        resulting_quantity=approved_quantity,
        reason_code=reason_code,
        manager_comment=manager_comment,
        simulated_only=simulated_only,
    )
    return CartLineContract.model_validate(
        {
            **line.model_dump(),
            "proposed_quantity": resulting_quantity,
            "approved_quantity": approved_quantity,
            "decision": decision,
            "override_reason_code": reason_code,
            "manager_comment": manager_comment,
            "review_history": [*line.review_history, event],
        }
    )


def validate_cart_ready_for_approval(lines: list[CartLineContract]) -> None:
    """Require every line to be resolved and at least one purchasable line to remain."""

    if any(line.decision == CartLineDecision.PENDING for line in lines):
        raise ValueError("all cart lines must be reviewed before final approval")
    active = [
        line
        for line in lines
        if line.decision in {CartLineDecision.ACCEPTED, CartLineDecision.OVERRIDDEN}
    ]
    if not active:
        raise ValueError("at least one accepted or overridden line is required")
    for line in active:
        if line.approved_quantity is None or line.approved_quantity <= 0:
            raise ValueError("active cart lines require a positive approved quantity")
