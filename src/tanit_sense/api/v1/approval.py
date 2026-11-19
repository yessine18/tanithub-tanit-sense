"""Authenticated human approval for constraint-checked replenishment proposals."""

from __future__ import annotations

import hashlib
import hmac
import logging
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from typing import Protocol
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AliasChoices, BaseModel, Field

from tanit_sense.agents.prompt_templates import sanitize_untrusted_text
from tanit_sense.api.auth import AuthenticatedPrincipal
from tanit_sense.api.dependencies import get_idempotency_store, get_session_factory
from tanit_sense.core.config import settings
from tanit_sense.core.exceptions import (
    BudgetExceededException,
    TenantAuthorizationException,
    UpstreamSourcingException,
)
from tanit_sense.core.security import PlatformRole, compute_po_idempotency_key, decode_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.replenishment import ReplenishmentSolver
from tanit_sense.infrastructure.audit import AuditLogger
from tanit_sense.infrastructure.b2b_client import (
    DraftPORequest,
    DraftPOResponse,
    TanitHubB2BClient,
)
from tanit_sense.infrastructure.cache import IdempotencyStore
from tanit_sense.infrastructure.db.session import get_tenant_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/hitl", tags=["HITL Approvals"])


class HITLAction(StrEnum):
    APPROVE = "APPROVE"
    EDIT_AND_APPROVE = "EDIT_AND_APPROVE"
    CHANGE_QUANTITY = "CHANGE_QUANTITY"
    REJECT = "REJECT"
    SNOOZE_48H = "SNOOZE_48H"


class RejectionReasonCode(StrEnum):
    CASH_FLOW_TIGHT = "CASH_FLOW_TIGHT"
    SUPPLIER_QUALITY_ISSUE = "SUPPLIER_QUALITY_ISSUE"
    MANUAL_RESTOCK_ALREADY_PLACED = "MANUAL_RESTOCK_ALREADY_PLACED"
    OVERSTOCK_RISK = "OVERSTOCK_RISK"
    OTHER = "OTHER"


class HITLChannel(StrEnum):
    WEB_DASHBOARD = "WEB_DASHBOARD"
    N8N_WEBHOOK = "N8N_WEBHOOK"
    WHATSAPP = "WHATSAPP"
    TELEGRAM = "TELEGRAM"
    MOBILE_PUSH = "MOBILE_PUSH"


class HITLDecisionRequest(BaseModel):
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    batch_date: date
    action: HITLAction
    recommended_quantity: int = Field(ge=0)
    edited_quantity: int | None = Field(
        default=None,
        ge=1,
        validation_alias=AliasChoices("edited_quantity", "modified_quantity"),
    )
    carton_pack_qty: int = Field(default=1, ge=1)
    min_order_qty: int = Field(default=1, ge=1)
    expected_unit_price_tnd: float = Field(gt=0.0)
    monthly_budget_remaining_tnd: float | None = Field(default=None, ge=0.0)
    rejection_reason_code: RejectionReasonCode | None = None
    manager_comment: str = Field(default="", max_length=500)
    channel: HITLChannel = HITLChannel.WEB_DASHBOARD
    channel_signature: str | None = None


class HITLDecisionResponse(BaseModel):
    recommendation_id: UUID
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str
    action: HITLAction
    status: str
    approved_quantity: int = Field(ge=0)
    total_landed_cost_tnd: float = Field(ge=0.0)
    idempotency_key: str | None = None
    draft_po: DraftPOResponse | None = None
    snoozed_until: datetime | None = None
    rejection_reason_code: RejectionReasonCode | None = None
    decided_at: datetime


class AuditRecorderProtocol(Protocol):
    async def record(
        self,
        *,
        principal: AuthenticatedPrincipal,
        action: str,
        entity_id: UUID,
        payload: dict[str, object],
    ) -> None: ...


class DBAuditRecorder:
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
                entity_type="replenishment_proposal",
                entity_id=str(entity_id),
                payload=payload,
            )


def compute_channel_hmac_signature(
    *, recommendation_id: UUID, action: HITLAction, batch_date: date, secret_key: str
) -> str:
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
    if not provided_signature:
        raise TenantAuthorizationException("Missing HMAC signature for omnichannel action")
    expected = compute_channel_hmac_signature(
        recommendation_id=recommendation_id,
        action=action,
        batch_date=batch_date,
        secret_key=secret_key,
    )
    if not hmac.compare_digest(expected, provided_signature.strip().lower()):
        raise TenantAuthorizationException("Invalid HMAC signature for omnichannel action")


async def process_hitl_decision(
    *,
    recommendation_id: UUID,
    principal: AuthenticatedPrincipal,
    request: HITLDecisionRequest,
    b2b_client: TanitHubB2BClient | None,
    secret_key: str,
    now_utc: datetime | None = None,
) -> HITLDecisionResponse:
    """Apply an explicit manager action; only approvals may create an idempotent draft PO."""
    decided_at = now_utc or datetime.now(UTC)
    if request.channel not in (HITLChannel.WEB_DASHBOARD, HITLChannel.N8N_WEBHOOK):
        verify_channel_hmac_signature(
            recommendation_id=recommendation_id,
            action=request.action,
            batch_date=request.batch_date,
            provided_signature=request.channel_signature,
            secret_key=secret_key,
        )

    if request.action == HITLAction.REJECT:
        if request.rejection_reason_code is None:
            raise ValueError("rejection_reason_code is mandatory when rejecting a proposal")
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

    if request.action in (HITLAction.EDIT_AND_APPROVE, HITLAction.CHANGE_QUANTITY):
        if request.edited_quantity is None:
            raise ValueError("edited_quantity is required for a quantity override")
        final_quantity = request.edited_quantity
    else:
        final_quantity = request.recommended_quantity

    if final_quantity < request.min_order_qty:
        raise ValueError("Approved quantity violates the supplier MOQ")
    if final_quantity % request.carton_pack_qty != 0:
        raise ValueError("Approved quantity must be a multiple of the carton pack quantity")

    landed_cost = round(
        final_quantity
        * request.expected_unit_price_tnd
        * (1.0 + ReplenishmentSolver.PLATFORM_FEE_RATE),
        2,
    )
    if (
        request.monthly_budget_remaining_tnd is not None
        and landed_cost > request.monthly_budget_remaining_tnd
    ):
        raise BudgetExceededException("Approved landed cost exceeds the remaining budget")
    if b2b_client is None:
        raise UpstreamSourcingException("B2B sourcing client is not configured")

    idempotency_key = compute_po_idempotency_key(
        store_id=request.store_id,
        sku_bcu=request.sku_bcu,
        approved_qty=final_quantity,
        recommendation_id=recommendation_id,
        batch_date=request.batch_date,
    )
    draft_po = await b2b_client.submit_draft_purchase_order(
        DraftPORequest(
            tenant_id=principal.tenant_id,
            store_id=request.store_id,
            recommendation_id=recommendation_id,
            sku_bcu=request.sku_bcu,
            approved_qty=final_quantity,
            expected_unit_price_tnd=request.expected_unit_price_tnd,
            batch_date=request.batch_date,
            manager_approved=True,
        )
    )
    return HITLDecisionResponse(
        recommendation_id=recommendation_id,
        tenant_id=principal.tenant_id,
        store_id=request.store_id,
        sku_bcu=request.sku_bcu,
        action=request.action,
        status="DRAFT_PO_SUBMITTED",
        approved_quantity=final_quantity,
        total_landed_cost_tnd=landed_cost,
        idempotency_key=idempotency_key,
        draft_po=draft_po,
        decided_at=decided_at,
    )


async def get_b2b_client(
    idempotency_store: IdempotencyStore = Depends(get_idempotency_store),
) -> AsyncIterator[TanitHubB2BClient]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        yield TanitHubB2BClient(
            base_url=settings.TANITHUB_B2B_API_URL,
            idempotency_store=idempotency_store,
            http_client=client,
        )


def get_audit_recorder() -> AuditRecorderProtocol:
    return DBAuditRecorder()


_bearer_scheme = HTTPBearer(auto_error=False)


async def get_decision_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedPrincipal:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer authorization token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = decode_access_token(credentials.credentials, settings.SECRET_KEY)
    except TenantAuthorizationException as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.message,
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    principal = AuthenticatedPrincipal(
        user_id=claims.sub,
        tenant_id=claims.tenant_id,
        role=claims.role,
        subscription_tier=claims.subscription_tier,
    )
    allowed_roles = {
        PlatformRole.TENANT_PURCHASER,
        PlatformRole.TENANT_ADMIN,
        PlatformRole.PLATFORM_ADMIN,
    }
    if (
        principal.subscription_tier == SubscriptionTier.STARTER
        or principal.role not in allowed_roles
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Approval not permitted")
    return principal


@router.post("/cards/{recommendation_id}/decision", response_model=HITLDecisionResponse)
async def decide_restock_card(
    recommendation_id: UUID,
    request: HITLDecisionRequest,
    principal: AuthenticatedPrincipal = Depends(get_decision_principal),
    b2b_client: TanitHubB2BClient = Depends(get_b2b_client),
    audit_recorder: AuditRecorderProtocol = Depends(get_audit_recorder),
) -> HITLDecisionResponse:
    try:
        response = await process_hitl_decision(
            recommendation_id=recommendation_id,
            principal=principal,
            request=request,
            b2b_client=b2b_client,
            secret_key=settings.SECRET_KEY,
        )
    except TenantAuthorizationException as exc:
        raise HTTPException(status_code=403, detail=exc.message) from exc
    except (ValueError, BudgetExceededException) as exc:
        detail = exc.message if isinstance(exc, BudgetExceededException) else str(exc)
        raise HTTPException(status_code=422, detail=detail) from exc
    except UpstreamSourcingException as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc

    await audit_recorder.record(
        principal=principal,
        action=f"HITL_{request.action.value}",
        entity_id=recommendation_id,
        payload={
            "store_id": str(request.store_id),
            "sku_bcu": request.sku_bcu,
            "status": response.status,
            "approved_quantity": response.approved_quantity,
            "channel": request.channel.value,
            "manager_comment": sanitize_untrusted_text(request.manager_comment, max_len=240),
            "idempotency_key": response.idempotency_key,
        },
    )
    return response
