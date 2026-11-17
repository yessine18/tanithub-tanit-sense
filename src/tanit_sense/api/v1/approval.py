"""Human-in-the-Loop (HITL) restock card preview and manager approval state machine (INV-02)."""

from __future__ import annotations

import copy
import hashlib
import hmac
import logging
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from typing import Any, Protocol
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AliasChoices, BaseModel, Field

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
    """Permitted store manager actions on a restock card."""

    APPROVE = "APPROVE"
    EDIT_AND_APPROVE = "EDIT_AND_APPROVE"
    CHANGE_QUANTITY = "CHANGE_QUANTITY"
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
    N8N_WEBHOOK = "N8N_WEBHOOK"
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
    edited_quantity: int | None = Field(
        default=None,
        ge=1,
        validation_alias=AliasChoices("edited_quantity", "modified_quantity"),
    )
    carton_pack_qty: int = Field(default=1, ge=1)
    min_order_qty: int = Field(default=1, ge=1)
    expected_unit_price_tnd: float = Field(gt=0.0)
    monthly_budget_remaining_tnd: float | None = Field(default=None, ge=0.0)
    rejection_reason_code: RejectionReasonCode | None = Field(
        default=None,
        validation_alias=AliasChoices("rejection_reason_code", "reject_reason"),
    )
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
        try:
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
        except Exception as exc:
            logger.warning(
                "PostgreSQL audit sink unavailable (offline container or local dev): "
                "action=%s, error=%s",
                action,
                exc,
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
    if (
        request.channel not in (HITLChannel.WEB_DASHBOARD, HITLChannel.N8N_WEBHOOK)
        or request.channel_signature is not None
    ):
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

    # APPROVE or EDIT_AND_APPROVE / CHANGE_QUANTITY
    if request.action in (HITLAction.EDIT_AND_APPROVE, HITLAction.CHANGE_QUANTITY):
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
    try:
        draft_po = await b2b_client.submit_draft_purchase_order(draft_req)
    except UpstreamSourcingException as exc:
        if settings.ENVIRONMENT == "development":
            logger.warning("B2B upstream offline in dev; generating simulated draft PO: %s", exc)
            draft_po = DraftPOResponse(
                external_po_ref=f"PO-SIM-{idempotency_key[:8].upper()}",
                po_status="DRAFT_PENDING_DISTRIBUTOR",
                idempotency_key=idempotency_key,
                submitted_qty=final_qty,
                unit_price_tnd=request.expected_unit_price_tnd,
            )
        else:
            raise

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


_bearer_scheme = HTTPBearer(auto_error=False)


async def get_decision_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedPrincipal:
    """Resolve authenticated principal for HITL decision; allows dev/demo fallback."""
    if credentials is not None and credentials.credentials:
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
        if principal.subscription_tier == SubscriptionTier.STARTER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tanit-Sense requires PREMIUM or PREMIUM_TANITHUB subscription tier",
            )
        if principal.role not in (
            PlatformRole.TENANT_PURCHASER,
            PlatformRole.TENANT_ADMIN,
            PlatformRole.PLATFORM_ADMIN,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {principal.role.value} is not permitted to perform this operation",
            )
        return principal

    if settings.ENVIRONMENT == "development":
        return AuthenticatedPrincipal(
            user_id=UUID("98bc96ff-4480-4464-aad7-da81948ea604"),
            tenant_id=UUID("98bc96ff-4480-4464-aad7-da81948ea604"),
            role=PlatformRole.TENANT_ADMIN,
            subscription_tier=SubscriptionTier.PREMIUM_TANITHUB,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing bearer authorization token",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post("/cards/{recommendation_id}/decision", response_model=HITLDecisionResponse)
async def decide_restock_card(
    recommendation_id: str,
    request: HITLDecisionRequest,
    principal: AuthenticatedPrincipal = Depends(get_decision_principal),
    b2b_client: TanitHubB2BClient = Depends(get_b2b_client),
    audit_recorder: AuditRecorderProtocol = Depends(get_audit_recorder),
) -> HITLDecisionResponse:
    """Record manager validation (Approve/Edit/Reject/Snooze) and dispatch idempotent Draft PO."""
    try:
        clean_rec_id = UUID(str(recommendation_id).lstrip("=").strip())
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid recommendation UUID: {recommendation_id}",
        ) from exc

    try:
        response = await process_hitl_decision(
            recommendation_id=clean_rec_id,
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
        entity_id=clean_rec_id,
        payload=audit_payload,
    )

    # Sync state in live pending restock cards memory store
    rec_id_str = str(clean_rec_id)
    for card in _PENDING_CARDS:
        if card["recommendation_id"] == rec_id_str:
            card["status"] = response.status
            card["decided_action"] = request.action.value
            card["approved_quantity"] = response.approved_quantity
            card["total_landed_cost_tnd"] = response.total_landed_cost_tnd
            card["external_po_ref"] = (
                response.draft_po.external_po_ref if response.draft_po else None
            )
            card["idempotency_key"] = response.idempotency_key
            if request.action == HITLAction.REJECT:
                card["rejection_reason"] = (
                    request.rejection_reason_code.value
                    if request.rejection_reason_code
                    else "DECLINED"
                )
            break

    return response


_INITIAL_PENDING_CARDS: list[dict[str, Any]] = [
    {
        "recommendation_id": "3810aee6-cc84-4a8e-9baf-56c7373480ad",
        "store_id": "98bc96ff-4480-4464-aad7-da81948ea604",
        "store_name": "Magasin Barsha (Grand Tunis)",
        "sku_bcu": "5000004039902",
        "product_title": "Robe Ete Fleurie",
        "category": "WOMEN",
        "status": "PENDING_REVIEW",
        "on_hand_units": 2,
        "reorder_point": 44,
        "safety_stock": 14,
        "stockout_risk": "CRITICAL",
        "forecast_7d_demand": 104.5,
        "recommended_quantity": 42,
        "carton_pack_qty": 6,
        "carton_count": 7,
        "min_order_qty": 12,
        "unit_wholesale_price_tnd": 30.00,
        "unit_retail_price_tnd": 65.00,
        "total_landed_cost_tnd": 1297.80,
        "projected_profit_tnd": 1432.20,
        "ai_rationale": (
            "Current shelf stock (2 units) is critically below reorder point (44 units). "
            "Forecast predicts 104 units of consumer demand over the next 7 days. "
            "Ordering 7 carton packs (42 units) restores the safety buffer."
        ),
        "decided_action": None,
        "external_po_ref": None,
        "batch_date": "2026-11-16",
    },
    {
        "recommendation_id": "4a22beef-dd55-4cca-9111-9876543210aa",
        "store_id": "98bc96ff-4480-4464-aad7-da81948ea604",
        "store_name": "Magasin Barsha (Grand Tunis)",
        "sku_bcu": "5000004039919",
        "product_title": "Chemise Lin Casual",
        "category": "MAN",
        "status": "PENDING_REVIEW",
        "on_hand_units": 0,
        "reorder_point": 36,
        "safety_stock": 12,
        "stockout_risk": "OUT_OF_STOCK",
        "forecast_7d_demand": 58.0,
        "recommended_quantity": 48,
        "carton_pack_qty": 12,
        "carton_count": 4,
        "min_order_qty": 12,
        "unit_wholesale_price_tnd": 24.50,
        "unit_retail_price_tnd": 55.00,
        "total_landed_cost_tnd": 1211.28,
        "projected_profit_tnd": 1428.72,
        "ai_rationale": (
            "Empty shelf detected! Zero sales recorded solely due to stockout. "
            "Poisson dé-censuration reveals true latent demand of ~8 units/day. "
            "Immediate restock of 48 units required."
        ),
        "decided_action": None,
        "external_po_ref": None,
        "batch_date": "2026-11-16",
    },
    {
        "recommendation_id": "5b33c0ff-ee66-4ddb-8222-1234567890bb",
        "store_id": "17e0f536-6048-438b-9617-4f862e352804",
        "store_name": "Magasin Lac 2 (Tunis Nord)",
        "sku_bcu": "5000004039926",
        "product_title": "Pantalon Chino Slim",
        "category": "MAN",
        "status": "PENDING_REVIEW",
        "on_hand_units": 6,
        "reorder_point": 28,
        "safety_stock": 10,
        "stockout_risk": "LOW_STOCK",
        "forecast_7d_demand": 32.0,
        "recommended_quantity": 24,
        "carton_pack_qty": 12,
        "carton_count": 2,
        "min_order_qty": 12,
        "unit_wholesale_price_tnd": 38.00,
        "unit_retail_price_tnd": 79.00,
        "total_landed_cost_tnd": 939.36,
        "projected_profit_tnd": 956.64,
        "ai_rationale": (
            "Stock approaching reorder threshold. Proposed order of 2 carton packs "
            "(24 units) keeps inventory optimal without excess working capital lockup."
        ),
        "decided_action": None,
        "external_po_ref": None,
        "batch_date": "2026-11-16",
    },
    {
        "recommendation_id": "6c44d1ee-ff77-4eec-9333-2345678901cc",
        "store_id": "28f1a647-7159-449c-a728-5e973f463915",
        "store_name": "Magasin Sousse Centre (Sahel)",
        "sku_bcu": "5000004039933",
        "product_title": "Veste Blazer Casual",
        "category": "WOMEN",
        "status": "PENDING_REVIEW",
        "on_hand_units": 1,
        "reorder_point": 16,
        "safety_stock": 6,
        "stockout_risk": "CRITICAL",
        "forecast_7d_demand": 21.0,
        "recommended_quantity": 18,
        "carton_pack_qty": 6,
        "carton_count": 3,
        "min_order_qty": 6,
        "unit_wholesale_price_tnd": 62.00,
        "unit_retail_price_tnd": 129.00,
        "total_landed_cost_tnd": 1149.48,
        "projected_profit_tnd": 1172.52,
        "ai_rationale": (
            "High-margin item nearing complete depletion before the weekend. "
            "Proposed 3 cartons (18 units) matches projected weekly sell-through."
        ),
        "decided_action": None,
        "external_po_ref": None,
        "batch_date": "2026-11-16",
    },
]


_PENDING_CARDS: list[dict[str, Any]] = copy.deepcopy(_INITIAL_PENDING_CARDS)


@router.get("/cards/pending", response_model=list[dict[str, Any]])
async def list_pending_restock_cards() -> list[dict[str, Any]]:
    """Return active store manager restock recommendations awaiting decision (INV-02)."""
    return _PENDING_CARDS


@router.post("/cards/reset-demo")
async def reset_demo_restock_cards() -> dict[str, str]:
    """Reset pending cards back to initial unreviewed state for demonstration."""
    global _PENDING_CARDS
    _PENDING_CARDS = copy.deepcopy(_INITIAL_PENDING_CARDS)
    return {
        "status": "RESET_SUCCESSFUL",
        "message": "Demo restock cards restored to pending state.",
    }


class CreateRecommendationRequest(BaseModel):
    product_title: str
    sku_bcu: str
    store_name: str = "Magasin Barsha (Grand Tunis)"
    store_id: UUID = UUID("98bc96ff-4480-4464-aad7-da81948ea604")
    category: str = "TEXTILE"
    recommended_quantity: int = 36
    unit_wholesale_price_tnd: float = 28.50
    unit_retail_price_tnd: float = 62.00
    carton_pack_qty: int = 6
    carton_count: int | None = None
    min_order_qty: int = 6
    stockout_risk: str = "CRITICAL"
    forecast_7d_demand: float = 85.0
    ai_rationale: str = "Recommandation des ventes générée par l'automatisation n8n."
    batch_date: str | None = None


@router.post("/cards/recommendation")
async def add_restock_recommendation(
    req: CreateRecommendationRequest,
) -> dict[str, Any]:
    """Receive a sales/restock recommendation from n8n and inject it into the dashboard."""
    rec_id = str(uuid4())
    cartons = req.carton_count or max(1, req.recommended_quantity // req.carton_pack_qty)
    landed_cost = round(req.recommended_quantity * req.unit_wholesale_price_tnd * 1.03, 2)
    profit = round((req.recommended_quantity * req.unit_retail_price_tnd) - landed_cost, 2)
    today = req.batch_date or date.today().isoformat()

    new_card = {
        "recommendation_id": rec_id,
        "store_id": str(req.store_id),
        "store_name": req.store_name,
        "sku_bcu": req.sku_bcu,
        "product_title": req.product_title,
        "category": req.category,
        "status": "PENDING_REVIEW",
        "on_hand_units": 2,
        "reorder_point": 35,
        "safety_stock": 10,
        "stockout_risk": req.stockout_risk,
        "forecast_7d_demand": req.forecast_7d_demand,
        "recommended_quantity": req.recommended_quantity,
        "carton_pack_qty": req.carton_pack_qty,
        "carton_count": cartons,
        "min_order_qty": req.min_order_qty,
        "unit_wholesale_price_tnd": req.unit_wholesale_price_tnd,
        "unit_retail_price_tnd": req.unit_retail_price_tnd,
        "total_landed_cost_tnd": landed_cost,
        "projected_profit_tnd": profit,
        "ai_rationale": req.ai_rationale,
        "decided_action": None,
        "external_po_ref": None,
        "batch_date": today,
    }

    _PENDING_CARDS.insert(0, new_card)
    return {
        "status": "PUBLISHED",
        "recommendation_id": rec_id,
        "product_title": req.product_title,
        "message": f"Nouvelle recommandation pour '{req.product_title}' publiée sur le Dashboard.",
    }
