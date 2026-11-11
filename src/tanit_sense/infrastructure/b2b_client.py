"""Authenticated, idempotent, SSRF-guarded B2B client for b2b.tanithub.com."""

from __future__ import annotations

from datetime import date
from urllib.parse import urlparse
from uuid import UUID

import httpx
from pydantic import BaseModel, Field

from tanit_sense.core.exceptions import (
    TenantAuthorizationException,
    UpstreamSourcingException,
)
from tanit_sense.core.security import compute_po_idempotency_key
from tanit_sense.infrastructure.cache import IdempotencyStore

ALLOWED_B2B_HOSTS: frozenset[str] = frozenset({"b2b.tanithub.com", "logistics.tanithub.com"})


class DraftPORequest(BaseModel):
    """Explicitly manager-approved purchase order payload targeting b2b.tanithub.com."""

    tenant_id: UUID
    store_id: UUID
    recommendation_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    approved_qty: int = Field(ge=1)
    expected_unit_price_tnd: float = Field(gt=0.0)
    batch_date: date
    manager_approved: bool


class UpstreamCatalogQuote(BaseModel):
    """Live stock and price quote fetched from upstream B2B catalog before PO creation."""

    sku_bcu: str
    available_stock: int = Field(ge=0)
    current_unit_price_tnd: float = Field(gt=0.0)


class DraftPOResponse(BaseModel):
    """Official B2B draft PO acknowledgment."""

    external_po_ref: str
    po_status: str = "DRAFT_PENDING_DISTRIBUTOR"
    idempotency_key: str
    submitted_qty: int
    unit_price_tnd: float


def validate_outbound_b2b_url(base_url: str) -> str:
    """Prevent SSRF by enforcing HTTPS and explicit TanitHub allowlisted domains."""
    parsed = urlparse(base_url.strip())
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_B2B_HOSTS:
        raise UpstreamSourcingException(f"Blocked outbound B2B URL outside allowlist: {base_url!r}")
    return base_url.rstrip("/")


class TanitHubB2BClient:
    """Submits strictly human-approved draft POs with Redis SHA-256 idempotency locks."""

    def __init__(
        self,
        *,
        base_url: str,
        idempotency_store: IdempotencyStore,
        http_client: httpx.AsyncClient,
        service_token: str = "",
    ) -> None:
        self._base_url = validate_outbound_b2b_url(base_url)
        self._store = idempotency_store
        self._http = http_client
        self._service_token = service_token

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        headers: dict[str, str] = {"Accept": "application/json"}
        if self._service_token:
            headers["Authorization"] = f"Bearer {self._service_token}"
        if extra:
            headers.update(extra)
        return headers

    async def verify_upstream_quote(self, sku_bcu: str) -> UpstreamCatalogQuote:
        """Query b2b.tanithub.com for current stock availability and wholesale price."""
        try:
            resp = await self._http.get(
                f"{self._base_url}/b2b/catalog/{sku_bcu}",
                headers=self._headers(),
                timeout=10.0,
            )
            resp.raise_for_status()
            return UpstreamCatalogQuote.model_validate(resp.json())
        except httpx.HTTPError as exc:
            raise UpstreamSourcingException(
                f"Failed upstream B2B catalog verification for {sku_bcu}: {exc}"
            ) from exc

    async def submit_draft_purchase_order(self, req: DraftPORequest) -> DraftPOResponse:
        """Execute pre-flight checks, acquire SHA-256 lock, and submit DRAFT PO."""
        if not req.manager_approved:
            raise TenantAuthorizationException(
                "Zero automated B2B purchase orders permitted without manager approval (INV-02)"
            )

        idem_key = compute_po_idempotency_key(
            store_id=req.store_id,
            sku_bcu=req.sku_bcu,
            approved_qty=req.approved_qty,
            recommendation_id=req.recommendation_id,
            batch_date=req.batch_date,
        )
        lock_token = f"{req.tenant_id}:{req.recommendation_id}"
        acquired = await self._store.acquire_lock(idem_key, lock_token, ttl_seconds=86400)
        if not acquired:
            raise UpstreamSourcingException(
                f"Duplicate purchase order blocked by SHA-256 idempotency lock ({idem_key})"
            )

        try:
            quote = await self.verify_upstream_quote(req.sku_bcu)
            if quote.available_stock < req.approved_qty:
                raise UpstreamSourcingException(
                    f"Insufficient upstream stock for {req.sku_bcu}: "
                    f"requested={req.approved_qty}, available={quote.available_stock}"
                )
            if quote.current_unit_price_tnd > req.expected_unit_price_tnd:
                raise UpstreamSourcingException(
                    f"Upstream price increased for {req.sku_bcu} "
                    f"({req.expected_unit_price_tnd:.2f} -> {quote.current_unit_price_tnd:.2f}); "
                    "re-confirmation required"
                )
        except Exception:
            # Safe to release only before the remote POST is dispatched.
            await self._store.release_lock_if_matches(idem_key, lock_token)
            raise

        payload = {
            "store_id": str(req.store_id),
            "recommendation_id": str(req.recommendation_id),
            "sku_bcu": req.sku_bcu,
            "quantity": req.approved_qty,
            "unit_price_tnd": quote.current_unit_price_tnd,
            "status": "DRAFT_PENDING_DISTRIBUTOR",
        }
        try:
            resp = await self._http.post(
                f"{self._base_url}/b2b/purchase-orders",
                json=payload,
                headers=self._headers({"X-Idempotency-Key": idem_key}),
                timeout=15.0,
            )
            resp.raise_for_status()
            data = resp.json()
        except httpx.HTTPError as exc:
            # Keep idempotency lock intact after POST dispatch to prevent retry duplicates.
            raise UpstreamSourcingException(f"B2B draft PO dispatch failed: {exc}") from exc

        if not isinstance(data, dict) or not data.get("external_po_ref"):
            raise UpstreamSourcingException(
                "Upstream B2B PO response missing required 'external_po_ref'"
            )

        return DraftPOResponse(
            external_po_ref=str(data["external_po_ref"]),
            po_status=str(data.get("status", "DRAFT_PENDING_DISTRIBUTOR")),
            idempotency_key=idem_key,
            submitted_qty=req.approved_qty,
            unit_price_tnd=quote.current_unit_price_tnd,
        )
