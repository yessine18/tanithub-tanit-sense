"""Shared v1 contract primitives and store-manager decision contracts."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator


def _require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("datetime values must include a timezone offset")
    return value


AwareDateTime = Annotated[datetime, AfterValidator(_require_timezone)]


class VersionedContract(BaseModel):
    """Strict base for public contracts while the implementation remains replaceable."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, validate_assignment=True)

    contract_version: Literal["1.0"] = "1.0"


class AlertSeverity(StrEnum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AlertLifecycleState(StrEnum):
    DETECTED = "DETECTED"
    QUALIFIED = "QUALIFIED"
    DELIVERED = "DELIVERED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    SNOOZED = "SNOOZED"
    RESOLVED = "RESOLVED"
    EXPIRED = "EXPIRED"


class AlertAuditEvent(VersionedContract):
    state: AlertLifecycleState
    occurred_at: AwareDateTime
    actor_id: UUID | None = None
    note: str = Field(default="", max_length=240)


class BusinessAlertContract(VersionedContract):
    alert_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    affected_entity_type: str = Field(min_length=1, max_length=40)
    affected_entity_id: str = Field(min_length=1, max_length=160)
    alert_type: str = Field(min_length=1, max_length=80)
    severity: AlertSeverity
    confidence_score: float = Field(ge=0.0, le=1.0)
    evidence_window_start: AwareDateTime
    evidence_window_end: AwareDateTime
    source_versions: dict[str, str] = Field(min_length=1)
    first_observed_at: AwareDateTime
    last_observed_at: AwareDateTime
    recommended_action: str = Field(min_length=1, max_length=500)
    priority_score: float = Field(default=0.0, ge=0.0, le=100.0)
    lifecycle_state: AlertLifecycleState = AlertLifecycleState.DETECTED
    deduplication_key: str = Field(min_length=16, max_length=128)
    grouping_key: str | None = Field(default=None, min_length=8, max_length=128)
    occurrence_count: int = Field(default=1, ge=1)
    snoozed_until: AwareDateTime | None = None
    resolved_at: AwareDateTime | None = None
    cooldown_until: AwareDateTime | None = None
    audit_history: list[AlertAuditEvent] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def validate_windows(self) -> BusinessAlertContract:
        if self.evidence_window_end < self.evidence_window_start:
            raise ValueError("evidence_window_end cannot precede evidence_window_start")
        if self.last_observed_at < self.first_observed_at:
            raise ValueError("last_observed_at cannot precede first_observed_at")
        if self.lifecycle_state == AlertLifecycleState.SNOOZED and self.snoozed_until is None:
            raise ValueError("snoozed alerts require snoozed_until")
        if self.lifecycle_state == AlertLifecycleState.RESOLVED and self.resolved_at is None:
            raise ValueError("resolved alerts require resolved_at")
        return self


class CartLineDecision(StrEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    OVERRIDDEN = "OVERRIDDEN"
    REJECTED = "REJECTED"
    REMOVED = "REMOVED"


class CartDecisionReasonCode(StrEnum):
    LOCAL_STORE_KNOWLEDGE = "LOCAL_STORE_KNOWLEDGE"
    CASH_FLOW_TIGHT = "CASH_FLOW_TIGHT"
    OVERSTOCK_RISK = "OVERSTOCK_RISK"
    MANUAL_RESTOCK_ALREADY_PLACED = "MANUAL_RESTOCK_ALREADY_PLACED"
    SUPPLIER_OR_DELIVERY_CONSTRAINT = "SUPPLIER_OR_DELIVERY_CONSTRAINT"
    OTHER = "OTHER"


class CartReviewAuditEvent(VersionedContract):
    actor_user_id: UUID
    action: CartLineDecision
    occurred_at: AwareDateTime
    original_quantity: int = Field(ge=0)
    resulting_quantity: int = Field(ge=0)
    reason_code: CartDecisionReasonCode | None = None
    manager_comment: str = Field(default="", max_length=500)
    simulated_only: bool = False


class CartProposalState(StrEnum):
    DRAFT = "DRAFT"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class CartLineContract(VersionedContract):
    line_id: UUID = Field(default_factory=uuid4)
    recommendation_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    product_title: str = Field(default="", max_length=200)
    original_recommended_quantity: int = Field(ge=0)
    proposed_quantity: int = Field(ge=0)
    approved_quantity: int | None = Field(default=None, ge=0)
    carton_pack_quantity: int = Field(ge=1)
    minimum_order_quantity: int = Field(ge=1)
    unit_cost_tnd: float = Field(gt=0.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    evidence_references: list[str] = Field(default_factory=list, max_length=30)
    constraint_warnings: list[str] = Field(default_factory=list, max_length=20)
    decision: CartLineDecision = CartLineDecision.PENDING
    override_reason_code: CartDecisionReasonCode | None = None
    manager_comment: str = Field(default="", max_length=500)
    review_history: list[CartReviewAuditEvent] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def validate_quantities_and_override(self) -> CartLineContract:
        if self.proposed_quantity > 0:
            if self.proposed_quantity < self.minimum_order_quantity:
                raise ValueError("proposed_quantity cannot be below minimum_order_quantity")
            if self.proposed_quantity % self.carton_pack_quantity != 0:
                raise ValueError("proposed_quantity must be a carton pack multiple")
        decisions_requiring_reason = {
            CartLineDecision.OVERRIDDEN,
            CartLineDecision.REJECTED,
            CartLineDecision.REMOVED,
        }
        if self.decision in decisions_requiring_reason and not self.override_reason_code:
            raise ValueError("reason code is required for an override, rejection, or removal")
        return self


class CartProposalContract(VersionedContract):
    cart_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    created_at: AwareDateTime
    expires_at: AwareDateTime
    currency: Literal["TND"] = "TND"
    state: CartProposalState = CartProposalState.PENDING_APPROVAL
    lines: list[CartLineContract] = Field(min_length=1, max_length=500)
    approved_by_user_id: UUID | None = None
    approved_at: AwareDateTime | None = None

    @model_validator(mode="after")
    def validate_approval_and_expiry(self) -> CartProposalContract:
        if self.expires_at <= self.created_at:
            raise ValueError("expires_at must be after created_at")
        if self.state == CartProposalState.APPROVED:
            if self.approved_by_user_id is None or self.approved_at is None:
                raise ValueError("approved carts require actor and approval timestamp")
            unresolved = [line for line in self.lines if line.decision == CartLineDecision.PENDING]
            if unresolved:
                raise ValueError("approved carts cannot contain pending lines")
        return self


class FeedbackTargetType(StrEnum):
    FORECAST = "FORECAST"
    ALERT = "ALERT"
    CART = "CART"
    CART_LINE = "CART_LINE"
    EXPLANATION = "EXPLANATION"


class ManagerFeedbackAction(StrEnum):
    ACCEPTED = "ACCEPTED"
    OVERRIDDEN = "OVERRIDDEN"
    REJECTED = "REJECTED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    SNOOZED = "SNOOZED"
    HELPFUL = "HELPFUL"
    NOT_HELPFUL = "NOT_HELPFUL"


class ManagerFeedbackContract(VersionedContract):
    feedback_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    actor_user_id: UUID
    target_type: FeedbackTargetType
    target_id: UUID
    action: ManagerFeedbackAction
    reason_code: str | None = Field(default=None, max_length=80)
    comment: str = Field(default="", max_length=500)
    original_quantity: int | None = Field(default=None, ge=0)
    final_quantity: int | None = Field(default=None, ge=0)
    occurred_at: AwareDateTime
    source_channel: str = Field(default="WEB_DASHBOARD", min_length=1, max_length=40)

    @model_validator(mode="after")
    def validate_feedback_reason(self) -> ManagerFeedbackContract:
        actions_requiring_reason = {
            ManagerFeedbackAction.OVERRIDDEN,
            ManagerFeedbackAction.REJECTED,
        }
        if self.action in actions_requiring_reason and not self.reason_code:
            raise ValueError("reason_code is required for override or rejection feedback")
        if self.action == ManagerFeedbackAction.OVERRIDDEN and self.final_quantity is None:
            raise ValueError("final_quantity is required for quantity override feedback")
        return self


__all__ = [
    "AlertAuditEvent",
    "AlertLifecycleState",
    "AlertSeverity",
    "AwareDateTime",
    "BusinessAlertContract",
    "CartDecisionReasonCode",
    "CartLineContract",
    "CartLineDecision",
    "CartProposalContract",
    "CartProposalState",
    "CartReviewAuditEvent",
    "FeedbackTargetType",
    "ManagerFeedbackAction",
    "ManagerFeedbackContract",
    "VersionedContract",
]
