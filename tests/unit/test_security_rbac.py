"""Unit tests for HS256 JWT tokens, RBAC dependencies, IDOR defense, and idempotency keys."""

from __future__ import annotations

from datetime import date
from uuid import UUID, uuid4

import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from tanit_sense.api.auth import (
    AuthenticatedPrincipal,
    get_current_principal,
    require_roles,
    require_tanit_sense_subscription,
)
from tanit_sense.core.config import settings
from tanit_sense.core.exceptions import TenantAuthorizationException
from tanit_sense.core.security import (
    PlatformRole,
    compute_po_idempotency_key,
    create_access_token,
    decode_access_token,
)
from tanit_sense.domain.actors import SubscriptionTier


def _build_rbac_test_app() -> FastAPI:
    app = FastAPI()

    @app.get("/tenant-echo")
    async def tenant_echo(
        requested_store_id: UUID | None = None,  # noqa: ARG001 - intentional IDOR probe param
        principal: AuthenticatedPrincipal = Depends(require_tanit_sense_subscription),
    ) -> dict[str, str]:
        return {"tenant_id": str(principal.tenant_id), "role": principal.role.value}

    @app.post("/po/approve")
    async def approve_po(
        principal: AuthenticatedPrincipal = Depends(
            require_roles(PlatformRole.TENANT_PURCHASER, PlatformRole.TENANT_ADMIN)
        ),
    ) -> dict[str, str]:
        return {"approved_by_tenant": str(principal.tenant_id)}

    return app


def test_jwt_roundtrip_and_tamper_rejection() -> None:
    uid, tid = uuid4(), uuid4()
    token = create_access_token(
        user_id=uid,
        tenant_id=tid,
        role=PlatformRole.TENANT_PURCHASER,
        subscription_tier=SubscriptionTier.PREMIUM_TANITHUB,
        secret_key=settings.SECRET_KEY,
        now_ts=1_800_000_000,
    )
    claims = decode_access_token(token, settings.SECRET_KEY, now_ts=1_800_000_100)
    assert claims.sub == uid
    assert claims.tenant_id == tid
    assert claims.role == PlatformRole.TENANT_PURCHASER
    assert claims.subscription_tier == SubscriptionTier.PREMIUM_TANITHUB

    with pytest.raises(TenantAuthorizationException):
        decode_access_token(token + "x", settings.SECRET_KEY, now_ts=1_800_000_100)

    with pytest.raises(TenantAuthorizationException):
        decode_access_token(token, settings.SECRET_KEY, now_ts=1_800_005_000)


def test_po_idempotency_key_is_deterministic_and_collision_safe() -> None:
    sid, rec_id = uuid4(), uuid4()
    k1 = compute_po_idempotency_key(
        store_id=sid,
        sku_bcu="5000004039902",
        approved_qty=12,
        recommendation_id=rec_id,
        batch_date=date(2026, 11, 11),
    )
    k2 = compute_po_idempotency_key(
        store_id=sid,
        sku_bcu="5000004039902",
        approved_qty=12,
        recommendation_id=rec_id,
        batch_date=date(2026, 11, 11),
    )
    k3 = compute_po_idempotency_key(
        store_id=sid,
        sku_bcu="5000004039902",
        approved_qty=13,
        recommendation_id=rec_id,
        batch_date=date(2026, 11, 11),
    )
    assert len(k1) == 64
    assert k1 == k2
    assert k1 != k3


@pytest.mark.asyncio
async def test_fastapi_rbac_idor_and_subscription_gates() -> None:
    app = _build_rbac_test_app()
    jwt_tenant = uuid4()
    spoofed_other_tenant = uuid4()

    purchaser_token = create_access_token(
        user_id=uuid4(),
        tenant_id=jwt_tenant,
        role=PlatformRole.TENANT_PURCHASER,
        subscription_tier=SubscriptionTier.PREMIUM,
        secret_key=settings.SECRET_KEY,
    )
    viewer_token = create_access_token(
        user_id=uuid4(),
        tenant_id=jwt_tenant,
        role=PlatformRole.TENANT_VIEWER,
        subscription_tier=SubscriptionTier.PREMIUM,
        secret_key=settings.SECRET_KEY,
    )
    platform_admin_token = create_access_token(
        user_id=uuid4(),
        tenant_id=jwt_tenant,
        role=PlatformRole.PLATFORM_ADMIN,
        subscription_tier=SubscriptionTier.PREMIUM_TANITHUB,
        secret_key=settings.SECRET_KEY,
    )
    starter_token = create_access_token(
        user_id=uuid4(),
        tenant_id=jwt_tenant,
        role=PlatformRole.TENANT_PURCHASER,
        subscription_tier=SubscriptionTier.STARTER,
        secret_key=settings.SECRET_KEY,
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Missing token -> 401
        resp_unauth = await client.get("/tenant-echo")
        assert resp_unauth.status_code == 401

        # IDOR query param ignored; tenant comes strictly from JWT
        resp_idor = await client.get(
            f"/tenant-echo?requested_store_id={spoofed_other_tenant}",
            headers={"Authorization": f"Bearer {purchaser_token}"},
        )
        assert resp_idor.status_code == 200
        assert resp_idor.json()["tenant_id"] == str(jwt_tenant)

        # STARTER tier blocked -> 403
        resp_starter = await client.get(
            "/tenant-echo",
            headers={"Authorization": f"Bearer {starter_token}"},
        )
        assert resp_starter.status_code == 403

        # VIEWER and PLATFORM_ADMIN cannot approve POs -> 403
        resp_viewer = await client.post(
            "/po/approve",
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert resp_viewer.status_code == 403

        resp_admin = await client.post(
            "/po/approve",
            headers={"Authorization": f"Bearer {platform_admin_token}"},
        )
        assert resp_admin.status_code == 403

        # TENANT_PURCHASER succeeds -> 200
        resp_ok = await client.post(
            "/po/approve",
            headers={"Authorization": f"Bearer {purchaser_token}"},
        )
        assert resp_ok.status_code == 200
        assert resp_ok.json()["approved_by_tenant"] == str(jwt_tenant)

    # Confirm direct helper signature still resolves cleanly
    assert callable(get_current_principal)
