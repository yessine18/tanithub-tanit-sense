"""Unit & concurrency race tests for SSRF protection, HITL gates, and Redis idempotency."""

from __future__ import annotations

import asyncio
from datetime import date
from uuid import uuid4

import httpx
import pytest

from tanit_sense.core.exceptions import (
    TenantAuthorizationException,
    UpstreamSourcingException,
)
from tanit_sense.infrastructure.b2b_client import (
    DraftPORequest,
    TanitHubB2BClient,
    validate_outbound_b2b_url,
)
from tanit_sense.infrastructure.cache import InMemoryIdempotencyCache


def _make_req(*, approved: bool = True, expected_price: float = 16.91) -> DraftPORequest:
    return DraftPORequest(
        tenant_id=uuid4(),
        store_id=uuid4(),
        recommendation_id=uuid4(),
        sku_bcu="5000004039902",
        approved_qty=12,
        expected_unit_price_tnd=expected_price,
        batch_date=date(2026, 11, 11),
        manager_approved=approved,
    )


def test_ssrf_allowlist_blocks_disallowed_domains() -> None:
    assert validate_outbound_b2b_url("https://b2b.tanithub.com/api/v1/") == (
        "https://b2b.tanithub.com/api/v1"
    )
    for bad_url in (
        "http://b2b.tanithub.com/api/v1",
        "http://10.100.0.2:8000/v1",
        "https://169.254.169.254/latest/meta-data",
        "https://evil.example.org/api",
    ):
        with pytest.raises(UpstreamSourcingException):
            validate_outbound_b2b_url(bad_url)


@pytest.mark.asyncio
async def test_unapproved_po_halted_before_network_or_lock() -> None:
    called = False

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, json={})

    store = InMemoryIdempotencyCache()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = TanitHubB2BClient(
            base_url="https://b2b.tanithub.com/api/v1",
            idempotency_store=store,
            http_client=http_client,
        )
        with pytest.raises(TenantAuthorizationException):
            await client.submit_draft_purchase_order(_make_req(approved=False))

    assert not called


@pytest.mark.asyncio
async def test_concurrent_po_burst_submits_exactly_once() -> None:
    post_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal post_count
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "sku_bcu": "5000004039902",
                    "available_stock": 100,
                    "current_unit_price_tnd": 16.91,
                },
            )
        post_count += 1
        return httpx.Response(
            201,
            json={"external_po_ref": "PO-TN-2026-0001", "status": "DRAFT_PENDING_DISTRIBUTOR"},
        )

    store = InMemoryIdempotencyCache()
    req = _make_req(approved=True, expected_price=16.91)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = TanitHubB2BClient(
            base_url="https://b2b.tanithub.com/api/v1",
            idempotency_store=store,
            http_client=http_client,
        )
        results = await asyncio.gather(
            *(client.submit_draft_purchase_order(req) for _ in range(10)),
            return_exceptions=True,
        )

    successes = [r for r in results if not isinstance(r, BaseException)]
    failures = [r for r in results if isinstance(r, UpstreamSourcingException)]
    assert len(successes) == 1
    assert len(failures) == 9
    assert post_count == 1
    assert successes[0].po_status == "DRAFT_PENDING_DISTRIBUTOR"


@pytest.mark.asyncio
async def test_price_increase_holds_order_and_releases_pre_dispatch_lock() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "sku_bcu": "5000004039902",
                    "available_stock": 100,
                    "current_unit_price_tnd": 19.50,  # increased from 16.91
                },
            )
        return httpx.Response(
            201,
            json={"external_po_ref": "PO-TN-2026-0002", "status": "DRAFT_PENDING_DISTRIBUTOR"},
        )

    store = InMemoryIdempotencyCache()
    req = _make_req(approved=True, expected_price=16.91)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = TanitHubB2BClient(
            base_url="https://b2b.tanithub.com/api/v1",
            idempotency_store=store,
            http_client=http_client,
        )
        with pytest.raises(UpstreamSourcingException, match="Upstream price increased"):
            await client.submit_draft_purchase_order(req)

        # Pre-dispatch abort releases lock so manager re-confirmation at 19.50 succeeds cleanly
        reconfirm_req = DraftPORequest(**{**req.model_dump(), "expected_unit_price_tnd": 19.50})
        res = await client.submit_draft_purchase_order(reconfirm_req)
        assert res.external_po_ref == "PO-TN-2026-0002"
        assert res.unit_price_tnd == 19.50


@pytest.mark.asyncio
async def test_post_dispatch_network_error_retains_idempotency_lock() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "sku_bcu": "5000004039902",
                    "available_stock": 100,
                    "current_unit_price_tnd": 16.91,
                },
            )
        return httpx.Response(502, json={"detail": "Bad gateway"})

    store = InMemoryIdempotencyCache()
    req = _make_req(approved=True, expected_price=16.91)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = TanitHubB2BClient(
            base_url="https://b2b.tanithub.com/api/v1",
            idempotency_store=store,
            http_client=http_client,
        )
        with pytest.raises(UpstreamSourcingException, match="B2B draft PO dispatch failed"):
            await client.submit_draft_purchase_order(req)

        # Retry with identical payload must stay locked because POST was already dispatched
        with pytest.raises(UpstreamSourcingException, match="Duplicate purchase order blocked"):
            await client.submit_draft_purchase_order(req)
