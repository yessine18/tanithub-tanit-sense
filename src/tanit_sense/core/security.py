"""Cryptographic security primitives, JWT HS256 verification, and RBAC models."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import UTC, date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field

from tanit_sense.core.exceptions import TenantAuthorizationException
from tanit_sense.domain.actors import SubscriptionTier


class PlatformRole(StrEnum):
    """Authoritative deterministic RBAC roles for Tanit-Sense."""

    TENANT_VIEWER = "TENANT_VIEWER"
    TENANT_PURCHASER = "TENANT_PURCHASER"
    TENANT_ADMIN = "TENANT_ADMIN"
    DISTRIBUTOR_AGENT = "DISTRIBUTOR_AGENT"
    PLATFORM_ADMIN = "PLATFORM_ADMIN"


class TokenClaims(BaseModel):
    """Validated JWT claims extracted deterministically by FastAPI auth middleware."""

    sub: UUID
    tenant_id: UUID
    role: PlatformRole
    subscription_tier: SubscriptionTier = SubscriptionTier.PREMIUM
    exp: int = Field(gt=0)
    iat: int = Field(gt=0)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def create_access_token(
    *,
    user_id: UUID,
    tenant_id: UUID,
    role: PlatformRole,
    subscription_tier: SubscriptionTier = SubscriptionTier.PREMIUM,
    secret_key: str,
    expires_in_seconds: int = 3600,
    now_ts: int | None = None,
) -> str:
    """Sign a compact HS256 JWT access token."""
    if expires_in_seconds <= 0:
        raise ValueError("expires_in_seconds must be positive")
    issued_at = int(datetime.now(UTC).timestamp()) if now_ts is None else now_ts
    header_b64 = _b64url_encode(
        json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8")
    )
    payload_b64 = _b64url_encode(
        json.dumps(
            {
                "sub": str(user_id),
                "tenant_id": str(tenant_id),
                "role": role.value,
                "subscription_tier": subscription_tier.value,
                "iat": issued_at,
                "exp": issued_at + expires_in_seconds,
            },
            separators=(",", ":"),
        ).encode("utf-8")
    )
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(
    token: str,
    secret_key: str,
    now_ts: int | None = None,
) -> TokenClaims:
    """Verify HS256 JWT signature, algorithm header, expiry, and typed claims."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise TenantAuthorizationException("Malformed authorization token")

    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        if not isinstance(header, dict) or header.get("alg") != "HS256":
            raise TenantAuthorizationException("Unsupported JWT signing algorithm")

        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            raise TenantAuthorizationException("Invalid authorization token signature")

        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        claims = TokenClaims.model_validate(payload)
    except TenantAuthorizationException:
        raise
    except Exception as exc:
        raise TenantAuthorizationException("Invalid authorization token payload") from exc

    current_ts = int(datetime.now(UTC).timestamp()) if now_ts is None else now_ts
    if claims.exp <= current_ts:
        raise TenantAuthorizationException("Authorization token has expired")

    return claims


def compute_po_idempotency_key(
    *,
    store_id: UUID,
    sku_bcu: str,
    approved_qty: int,
    recommendation_id: UUID,
    batch_date: date,
) -> str:
    """Compute canonical SHA-256 idempotency key preventing duplicate B2B orders (INV-08)."""
    canonical = f"{store_id}|{sku_bcu}|{approved_qty}|{recommendation_id}|{batch_date.isoformat()}"
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def hash_canonical_payload(payload: dict[str, object]) -> str:
    """Compute SHA-256 digest of a canonically serialized JSON dictionary for audit logs."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
