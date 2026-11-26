"""Deterministic constraint checks and manager-review cart preparation."""

from __future__ import annotations

import math
from datetime import timedelta
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from tanit_sense.agents.tools import HybridForecastEvidence, StoreCandidateContext
from tanit_sense.domain.contracts import (
    AwareDateTime,
    CartLineContract,
    CartProposalContract,
    CartProposalState,
    VersionedContract,
)
from tanit_sense.domain.replenishment import (
    ReplenishmentDecision,
    ReplenishmentInput,
    ReplenishmentSolver,
)


class ConstraintCheckStatus(StrEnum):
    PASS = "PASS"
    WARNING = "WARNING"
    BLOCKED = "BLOCKED"


class CartPreparationBlocker(StrEnum):
    FORECAST_NOT_ACTIONABLE = "FORECAST_NOT_ACTIONABLE"
    STOCK_SUFFICIENT = "STOCK_SUFFICIENT"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    MOQ_VIOLATION = "MOQ_VIOLATION"
    PACK_VIOLATION = "PACK_VIOLATION"
    SUPPLIER_STOCK_INSUFFICIENT = "SUPPLIER_STOCK_INSUFFICIENT"
    SUPPLIER_SNAPSHOT_STALE = "SUPPLIER_SNAPSHOT_STALE"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    STORAGE_CAPACITY_EXCEEDED = "STORAGE_CAPACITY_EXCEEDED"
    DELIVERY_DAY_NOT_ACCEPTED = "DELIVERY_DAY_NOT_ACCEPTED"


class ConstraintCheck(VersionedContract):
    code: str = Field(min_length=1, max_length=80)
    status: ConstraintCheckStatus
    message: str = Field(min_length=1, max_length=300)


class CartPreparationOutcome(VersionedContract):
    replenishment: ReplenishmentDecision
    checks: list[ConstraintCheck] = Field(min_length=1, max_length=20)
    blockers: list[CartPreparationBlocker] = Field(default_factory=list, max_length=20)
    proposal: CartProposalContract | None = None
    cart_prepared: bool = False
    purchasing_authorized: bool = False

    @model_validator(mode="after")
    def validate_outcome(self) -> CartPreparationOutcome:
        if self.cart_prepared != (self.proposal is not None):
            raise ValueError("cart_prepared must match proposal presence")
        if self.proposal is not None and self.blockers:
            raise ValueError("prepared carts cannot carry blocking constraint failures")
        if self.purchasing_authorized:
            raise ValueError("cart preparation cannot authorize purchasing")
        return self


def calculate_replenishment(
    *,
    candidate: StoreCandidateContext,
    forecast: HybridForecastEvidence,
    service_level_z: float,
) -> ReplenishmentDecision:
    horizon = max(1, forecast.horizon_days)
    mean_daily = forecast.final_p50_units / horizon
    total_std = max(0.0, forecast.final_p90_units - forecast.final_p50_units) / 1.28155
    std_daily = total_std / math.sqrt(horizon)
    return ReplenishmentSolver.optimize_order_quantity(
        ReplenishmentInput(
            on_hand_units=candidate.current_on_hand,
            in_transit_units=candidate.in_transit_units,
            committed_units=candidate.committed_units,
            mean_daily_demand=mean_daily,
            std_daily_demand=std_daily,
            mean_lead_time_days=candidate.mean_lead_time_days,
            std_lead_time_days=candidate.std_lead_time_days,
            service_level_z=service_level_z,
            carton_pack_qty=candidate.carton_pack_qty,
            min_order_qty=candidate.min_order_qty,
            unit_retail_price=candidate.unit_retail_price_tnd,
            base_wholesale_price=candidate.wholesale_price_tnd,
            tiered_prices=candidate.tiered_prices,
        )
    )


def prepare_cart(
    *,
    candidate: StoreCandidateContext,
    forecast: HybridForecastEvidence,
    source_references: list[str],
    created_at: AwareDateTime,
    minimum_confidence: float,
    service_level_z: float,
    recommendation_id: UUID | None = None,
    replenishment: ReplenishmentDecision | None = None,
) -> CartPreparationOutcome:
    """Calculate a proposal and stop before review, approval, or purchasing."""

    decision = replenishment or calculate_replenishment(
        candidate=candidate, forecast=forecast, service_level_z=service_level_z
    )
    checks: list[ConstraintCheck] = []
    blockers: list[CartPreparationBlocker] = []

    actionable_states = {"READY", "COLD_START"}
    actionable = forecast.state.value in actionable_states
    checks.append(
        ConstraintCheck(
            code="FORECAST_STATE",
            status=(ConstraintCheckStatus.PASS if actionable else ConstraintCheckStatus.BLOCKED),
            message=f"Forecast state is {forecast.state.value}.",
        )
    )
    if not actionable:
        blockers.append(CartPreparationBlocker.FORECAST_NOT_ACTIONABLE)

    if not decision.is_restock_needed:
        checks.append(
            ConstraintCheck(
                code="RESTOCK_NEED",
                status=ConstraintCheckStatus.BLOCKED,
                message="Effective inventory meets the deterministic reorder point.",
            )
        )
        blockers.append(CartPreparationBlocker.STOCK_SUFFICIENT)

    confidence_passes = forecast.confidence_score >= minimum_confidence
    checks.append(
        ConstraintCheck(
            code="CONFIDENCE",
            status=(
                ConstraintCheckStatus.PASS if confidence_passes else ConstraintCheckStatus.BLOCKED
            ),
            message=(
                f"Forecast confidence {forecast.confidence_score:.0%} "
                f"against {minimum_confidence:.0%} minimum."
            ),
        )
    )
    if not confidence_passes:
        blockers.append(CartPreparationBlocker.LOW_CONFIDENCE)

    quantity = decision.recommended_quantity
    meets_moq = quantity == 0 or quantity >= candidate.min_order_qty
    checks.append(
        ConstraintCheck(
            code="MOQ",
            status=ConstraintCheckStatus.PASS if meets_moq else ConstraintCheckStatus.BLOCKED,
            message=f"Proposed {quantity} units; supplier MOQ is {candidate.min_order_qty}.",
        )
    )
    if not meets_moq:
        blockers.append(CartPreparationBlocker.MOQ_VIOLATION)

    meets_pack = quantity == 0 or quantity % candidate.carton_pack_qty == 0
    checks.append(
        ConstraintCheck(
            code="PACK_MULTIPLE",
            status=ConstraintCheckStatus.PASS if meets_pack else ConstraintCheckStatus.BLOCKED,
            message=(f"Proposed {quantity} units; carton pack is {candidate.carton_pack_qty}."),
        )
    )
    if not meets_pack:
        blockers.append(CartPreparationBlocker.PACK_VIOLATION)

    supplier_passes = quantity <= candidate.supplier_available_stock
    checks.append(
        ConstraintCheck(
            code="SUPPLIER_AVAILABILITY",
            status=(
                ConstraintCheckStatus.PASS if supplier_passes else ConstraintCheckStatus.BLOCKED
            ),
            message=(
                f"Supplier availability is {candidate.supplier_available_stock} units "
                f"for a {quantity}-unit proposal."
            ),
        )
    )
    if not supplier_passes:
        blockers.append(CartPreparationBlocker.SUPPLIER_STOCK_INSUFFICIENT)

    supplier_valid_on = candidate.supplier_valid_on
    if supplier_valid_on is None:
        checks.append(
            ConstraintCheck(
                code="SUPPLIER_FRESHNESS",
                status=ConstraintCheckStatus.WARNING,
                message="Supplier snapshot date is unavailable; revalidate before approval.",
            )
        )
    else:
        supplier_is_current = supplier_valid_on == candidate.current_date
        checks.append(
            ConstraintCheck(
                code="SUPPLIER_FRESHNESS",
                status=(
                    ConstraintCheckStatus.PASS
                    if supplier_is_current
                    else ConstraintCheckStatus.BLOCKED
                ),
                message=(
                    f"Supplier snapshot date is {supplier_valid_on.isoformat()}; "
                    f"decision date is {candidate.current_date.isoformat()}."
                ),
            )
        )
        if not supplier_is_current:
            blockers.append(CartPreparationBlocker.SUPPLIER_SNAPSHOT_STALE)

    budget = candidate.monthly_budget_remaining_tnd
    if budget is None:
        checks.append(
            ConstraintCheck(
                code="BUDGET",
                status=ConstraintCheckStatus.WARNING,
                message="Remaining monthly budget is not configured; revalidate before approval.",
            )
        )
    else:
        budget_passes = decision.total_landed_procurement_cost <= budget
        checks.append(
            ConstraintCheck(
                code="BUDGET",
                status=(
                    ConstraintCheckStatus.PASS if budget_passes else ConstraintCheckStatus.BLOCKED
                ),
                message=(
                    f"Landed cost is {decision.total_landed_procurement_cost:.2f} TND; "
                    f"remaining budget is {budget:.2f} TND."
                ),
            )
        )
        if not budget_passes:
            blockers.append(CartPreparationBlocker.BUDGET_EXCEEDED)

    capacity = candidate.storage_capacity_units
    projected_inventory = decision.effective_inventory + quantity
    if capacity is None:
        checks.append(
            ConstraintCheck(
                code="STORAGE_CAPACITY",
                status=ConstraintCheckStatus.WARNING,
                message="Storage capacity is not configured; revalidate before approval.",
            )
        )
    else:
        capacity_passes = projected_inventory <= capacity
        checks.append(
            ConstraintCheck(
                code="STORAGE_CAPACITY",
                status=(
                    ConstraintCheckStatus.PASS if capacity_passes else ConstraintCheckStatus.BLOCKED
                ),
                message=(
                    f"Projected inventory is {projected_inventory} units; "
                    f"configured capacity is {capacity}."
                ),
            )
        )
        if not capacity_passes:
            blockers.append(CartPreparationBlocker.STORAGE_CAPACITY_EXCEEDED)

    expected_delivery = candidate.current_date + timedelta(
        days=math.ceil(candidate.mean_lead_time_days)
    )
    accepted_days = candidate.accepted_delivery_days
    if not accepted_days:
        checks.append(
            ConstraintCheck(
                code="DELIVERY_DAY",
                status=ConstraintCheckStatus.WARNING,
                message=(
                    f"Expected delivery is {expected_delivery.isoformat()}; accepted days "
                    "are not configured."
                ),
            )
        )
    else:
        delivery_passes = expected_delivery.isoweekday() in accepted_days
        checks.append(
            ConstraintCheck(
                code="DELIVERY_DAY",
                status=(
                    ConstraintCheckStatus.PASS if delivery_passes else ConstraintCheckStatus.BLOCKED
                ),
                message=(
                    f"Expected delivery is {expected_delivery.isoformat()} "
                    f"(ISO day {expected_delivery.isoweekday()}); accepted days are "
                    f"{accepted_days}."
                ),
            )
        )
        if not delivery_passes:
            blockers.append(CartPreparationBlocker.DELIVERY_DAY_NOT_ACCEPTED)

    blockers = list(dict.fromkeys(blockers))
    if blockers:
        return CartPreparationOutcome(
            replenishment=decision,
            checks=checks,
            blockers=blockers,
        )

    warnings = [check.message for check in checks if check.status == ConstraintCheckStatus.WARNING]
    recommendation = recommendation_id or uuid4()
    proposal = CartProposalContract(
        tenant_id=candidate.tenant_id,
        store_id=candidate.store_id,
        created_at=created_at,
        expires_at=created_at + timedelta(hours=24),
        state=CartProposalState.DRAFT,
        lines=[
            CartLineContract(
                recommendation_id=recommendation,
                sku_bcu=candidate.sku_bcu,
                product_title=candidate.product_title,
                original_recommended_quantity=quantity,
                proposed_quantity=quantity,
                carton_pack_quantity=candidate.carton_pack_qty,
                minimum_order_quantity=candidate.min_order_qty,
                unit_cost_tnd=decision.effective_unit_cost,
                confidence_score=forecast.confidence_score,
                evidence_references=source_references,
                constraint_warnings=warnings,
            )
        ],
    )
    return CartPreparationOutcome(
        replenishment=decision,
        checks=checks,
        proposal=proposal,
        cart_prepared=True,
    )


__all__ = [
    "CartPreparationBlocker",
    "CartPreparationOutcome",
    "ConstraintCheck",
    "ConstraintCheckStatus",
    "calculate_replenishment",
    "prepare_cart",
]
