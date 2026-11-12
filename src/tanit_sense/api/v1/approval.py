"""Human-in-the-Loop (HITL) restock card preview and manager approval state machine (INV-02)."""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from typing import Protocol
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from tanit_sense.agents.orchestrator import RestockOrchestrator
from tanit_sense.agents.prompt_templates import sanitize_untrusted_text
from tanit_sense.agents.tools import RestockCardPayload, StoreCandidateContext
from tanit_sense.api.auth import (
    AuthenticatedPrincipal,
    require_roles,
    require_tanit_sense_subscription,
)
from tanit_sense.api.dependencies import get_idempotency_store, get_session_factory
from tanit_sense.core.config import settings
from tanit_sense.core.exceptions import (
    BudgetExceededException,
    DataQualityException,
    TenantAuthorizationException,
    UpstreamSourcingException,
)
from tanit_sense.core.security import PlatformRole, compute_po_idempotency_key
from tanit_sense.domain.replenishment import ReplenishmentSolver
from tanit_sense.infrastructure.audit import AuditLogger
from tanit_sense.infrastructure.b2b_client import (
    DraftPORequest,
    DraftPOResponse,
    TanitHubB2BClient,
)
from tanit_sense.infrastructure.cache import IdempotencyStore
from tanit_sense.infrastructure.db.session import get_tenant_session

router = APIRouter(prefix="/hitl", tags=["HITL Approvals"])


class HITLAction(StrEnum):
    """Permitted store manager actions on a restock card."""

    APPROVE = "APPROVE"
    EDIT_AND_APPROVE = "EDIT_AND_APPROVE"
    REJECT = "REJECT"
    SNOOZE_48H = "SNOOZE_48H"


class RejectionReasonCode(StrEnum):
    """Structured rejection reasons captured as manager feedback."""

    BUDGET_CONSTRAINT = "BUDGET_CONSTRAINT"
    LOCAL_PROMO_ENDED = "LOCAL_PROMO_ENDED"
    EXCESS_DISPLAY_STOCK = "EXCESS_DISPLAY_STOCK"
    SUPPLIER_PREFERENCE = "SUPPLIER_PREFERENCE"
    DEMAND_DOUBT = "DEMAND_DOUBT"
    OTHER = "OTHER"


class HITLChannel(StrEnum):
    """Omnichannel delivery surface used to submit manager validation."""

    WEB_DASHBOARD = "WEB_DASHBOARD"
    WHATSAPP = "WHATSAPP"
    TELEGRAM = "TELEGRAM"
    MOBILE_PUSH = "MOBILE_PUSH"


class HITLDecisionRequest(BaseModel):
    """Store manager approval, quantity override, snooze, or rejection payload."""

    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    batch_date: date
    action: HITLAction
    recommended_quantity: int = Field(ge=0)
    edited_quantity: int | None = Field(default=None, ge=1)
    carton_pack_qty: int = Field(default=1, ge=1)
    min_order_qty: int = Field(default=1, ge=1)
    expected_unit_price_tnd: float = Field(gt=0.0)
    monthly_budget_remaining_tnd: float | None = Field(default=None, ge=0.0)
    rejection_reason_code: RejectionReasonCode | None = None
    manager_comment: str = Field(default="", max_length=500)
    channel: HITLChannel = HITLChannel.WEB_DASHBOARD
    channel_signature: str | None = None


class HITLDecisionResponse(BaseModel):
    """Deterministic audit-backed outcome of a store manager HITL action."""

    recommendation_id: UUID
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str
    action: HITLAction
    status: str  # DRAFT_PO_SUBMITTED | REJECTED | SNOOZED
    approved_quantity: int = Field(ge=0)
    total_landed_cost_tnd: float = Field(ge=0.0)
    idempotency_key: str | None = None
    draft_po: DraftPOResponse | None = None
    snoozed_until: datetime | None = None
    rejection_reason_code: RejectionReasonCode | None = None
    decided_at: datetime


class AuditRecorderProtocol(Protocol):
    """Async sink abstraction for recording HITL governance audit events."""

    async def record(
        self,
        *,
        principal: AuthenticatedPrincipal,
        action: str,
        entity_id: UUID,
        payload: dict[str, object],
    ) -> None: ...


class DBAuditRecorder:
    """Default PostgreSQL-backed audit sink using tenant-scoped RLS session."""

    async def record(
        self,
        *,
        principal: AuthenticatedPrincipal,
        action: str,
        entity_id: UUID,
        payload: dict[str, object],
    ) -> None:
        session_factory = get_session_factory()
        async with get_tenant_session(session_factory, principal.tenant_id) as session:
            await AuditLogger.record_event(
                session,
                tenant_id=principal.tenant_id,
                actor_user_id=principal.user_id,
                actor_role=principal.role,
                action=action,
                entity_type="restock_recommendation",
                entity_id=str(entity_id),
                payload=payload,
            )


def compute_channel_hmac_signature(
    *,
    recommendation_id: UUID,
    action: HITLAction,
    batch_date: date,
    secret_key: str,
) -> str:
    """Compute canonical HMAC-SHA256 hex digest authenticating omnichannel webhook clicks."""
    message = f"{recommendation_id}:{action.value}:{batch_date.isoformat()}".encode()
    return hmac.new(secret_key.encode(), message, hashlib.sha256).hexdigest()


def verify_channel_hmac_signature(
    *,
    recommendation_id: UUID,
    action: HITLAction,
    batch_date: date,
    provided_signature: str | None,
    secret_key: str,
) -> None:
    """Verify omnichannel webhook callback authenticity using constant-time digest check."""
    if not provided_signature:
        raise TenantAuthorizationException(
            "Missing cryptographic HMAC signature for omnichannel HITL action"
        )
    expected = compute_channel_hmac_signature(
        recommendation_id=recommendation_id,
        action=action,
        batch_date=batch_date,
        secret_key=secret_key,
    )
    if not hmac.compare_digest(expected, provided_signature.strip().lower()):
        raise TenantAuthorizationException(
            "Invalid cryptographic HMAC signature for omnichannel HITL action"
        )


async def process_hitl_decision(
    *,
    recommendation_id: UUID,
    principal: AuthenticatedPrincipal,
    request: HITLDecisionRequest,
    b2b_client: TanitHubB2BClient | None,
    secret_key: str,
    now_utc: datetime | None = None,
) -> HITLDecisionResponse:
    """Execute HITL state machine; only dispatches Draft PO on explicit human approval."""
    decided_at = now_utc or datetime.now(UTC)
    if request.channel != HITLChannel.WEB_DASHBOARD or request.channel_signature is not None:
        verify_channel_hmac_signature(
            recommendation_id=recommendation_id,
            action=request.action,
            batch_date=request.batch_date,
            provided_signature=request.channel_signature,
            secret_key=secret_key,
        )

    if request.action == HITLAction.REJECT:
        if request.rejection_reason_code is None:
            raise ValueError("rejection_reason_code is mandatory when rejecting a restock card")
        return HITLDecisionResponse(
            recommendation_id=recommendation_id,
            tenant_id=principal.tenant_id,
            store_id=request.store_id,
            sku_bcu=request.sku_bcu,
            action=request.action,
            status="REJECTED",
            approved_quantity=0,
            total_landed_cost_tnd=0.0,
            rejection_reason_code=request.rejection_reason_code,
            decided_at=decided_at,
        )

    if request.action == HITLAction.SNOOZE_48H:
        return HITLDecisionResponse(
            recommendation_id=recommendation_id,
            tenant_id=principal.tenant_id,
            store_id=request.store_id,
            sku_bcu=request.sku_bcu,
            action=request.action,
            status="SNOOZED",
            approved_quantity=0,
            total_landed_cost_tnd=0.0,
            snoozed_until=decided_at + timedelta(hours=48),
            decided_at=decided_at,
        )

    # APPROVE or EDIT_AND_APPROVE
    if request.action == HITLAction.EDIT_AND_APPROVE:
        if request.edited_quantity is None:
            raise ValueError("edited_quantity is required for EDIT_AND_APPROVE")
        final_qty = request.edited_quantity
    else:
        final_qty = request.recommended_quantity

    if final_qty < 1:
        raise ValueError("Approved restock quantity must be at least 1 unit")
    if final_qty < request.min_order_qty:
        raise ValueError(
            f"Approved quantity {final_qty} violates supplier MOQ {request.min_order_qty}"
        )
    if final_qty % request.carton_pack_qty != 0:
        raise ValueError(
            f"Approved quantity {final_qty} must be a multiple of PCB {request.carton_pack_qty}"
        )

    landed_cost = round(
        final_qty * request.expected_unit_price_tnd * (1.0 + ReplenishmentSolver.PLATFORM_FEE_RATE),
        2,
    )
    if (
        request.monthly_budget_remaining_tnd is not None
        and landed_cost > request.monthly_budget_remaining_tnd
    ):
        raise BudgetExceededException(
            f"Approved landed cost {landed_cost:.2f} TND exceeds remaining budget "
            f"{request.monthly_budget_remaining_tnd:.2f} TND"
        )

    if b2b_client is None:
        raise UpstreamSourcingException("B2B sourcing client is not configured")

    idempotency_key = compute_po_idempotency_key(
        store_id=request.store_id,
        sku_bcu=request.sku_bcu,
        approved_qty=final_qty,
        recommendation_id=recommendation_id,
        batch_date=request.batch_date,
    )
    draft_req = DraftPORequest(
        tenant_id=principal.tenant_id,
        store_id=request.store_id,
        recommendation_id=recommendation_id,
        sku_bcu=request.sku_bcu,
        approved_qty=final_qty,
        expected_unit_price_tnd=request.expected_unit_price_tnd,
        batch_date=request.batch_date,
        manager_approved=True,
    )
    draft_po = await b2b_client.submit_draft_purchase_order(draft_req)

    return HITLDecisionResponse(
        recommendation_id=recommendation_id,
        tenant_id=principal.tenant_id,
        store_id=request.store_id,
        sku_bcu=request.sku_bcu,
        action=request.action,
        status="DRAFT_PO_SUBMITTED",
        approved_quantity=final_qty,
        total_landed_cost_tnd=landed_cost,
        idempotency_key=idempotency_key,
        draft_po=draft_po,
        decided_at=decided_at,
    )


def get_restock_orchestrator() -> RestockOrchestrator:
    """FastAPI DI provider for RestockOrchestrator."""
    return RestockOrchestrator()


async def get_b2b_client(
    idempotency_store: IdempotencyStore = Depends(get_idempotency_store),
) -> AsyncIterator[TanitHubB2BClient]:
    """FastAPI DI provider yielding lifecycle-managed TanitHubB2BClient."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        yield TanitHubB2BClient(
            base_url=settings.TANITHUB_B2B_API_URL,
            idempotency_store=idempotency_store,
            http_client=client,
        )


def get_audit_recorder() -> AuditRecorderProtocol:
    """FastAPI DI provider for governance audit event sink."""
    return DBAuditRecorder()


@router.post("/replenishment/preview", response_model=RestockCardPayload)
async def preview_restock_recommendation(
    candidate: StoreCandidateContext,
    principal: AuthenticatedPrincipal = Depends(require_tanit_sense_subscription),
    _role_guard: AuthenticatedPrincipal = Depends(
        require_roles(
            PlatformRole.TENANT_PURCHASER,
            PlatformRole.TENANT_ADMIN,
            PlatformRole.PLATFORM_ADMIN,
        )
    ),
    orchestrator: RestockOrchestrator = Depends(get_restock_orchestrator),
) -> RestockCardPayload:
    """Run closed-loop forecast & sizing preview; never submits B2B POs (INV-01, INV-02)."""
    if candidate.tenant_id != principal.tenant_id and principal.role != PlatformRole.PLATFORM_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant preview access denied",
        )
    try:
        return await orchestrator.run(candidate)
    except DataQualityException as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"detail": exc.message, "circuit_tripped": exc.circuit_tripped},
        ) from exc


@router.post("/cards/{recommendation_id}/decision", response_model=HITLDecisionResponse)
async def decide_restock_card(
    recommendation_id: UUID,
    request: HITLDecisionRequest,
    principal: AuthenticatedPrincipal = Depends(require_tanit_sense_subscription),
    _role_guard: AuthenticatedPrincipal = Depends(
        require_roles(
            PlatformRole.TENANT_PURCHASER,
            PlatformRole.TENANT_ADMIN,
            PlatformRole.PLATFORM_ADMIN,
        )
    ),
    b2b_client: TanitHubB2BClient = Depends(get_b2b_client),
    audit_recorder: AuditRecorderProtocol = Depends(get_audit_recorder),
) -> HITLDecisionResponse:
    """Record manager validation (Approve/Edit/Reject/Snooze) and dispatch idempotent Draft PO."""
    try:
        response = await process_hitl_decision(
            recommendation_id=recommendation_id,
            principal=principal,
            request=request,
            b2b_client=b2b_client,
            secret_key=settings.SECRET_KEY,
        )
    except TenantAuthorizationException as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=exc.message,
        ) from exc
    except (ValueError, BudgetExceededException) as exc:
        detail_msg = exc.message if isinstance(exc, BudgetExceededException) else str(exc)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=detail_msg,
        ) from exc
    except UpstreamSourcingException as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=exc.message,
        ) from exc

    audit_payload: dict[str, object] = {
        "store_id": str(request.store_id),
        "sku_bcu": request.sku_bcu,
        "action": request.action.value,
        "status": response.status,
        "approved_quantity": response.approved_quantity,
        "total_landed_cost_tnd": response.total_landed_cost_tnd,
        "channel": request.channel.value,
        "manager_comment": sanitize_untrusted_text(request.manager_comment, max_len=240),
        "idempotency_key": response.idempotency_key,
    }
    await audit_recorder.record(
        principal=principal,
        action=f"HITL_{request.action.value}",
        entity_id=recommendation_id,
        payload=audit_payload,
    )
    return response
