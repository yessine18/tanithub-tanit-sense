"""FastAPI JWT authentication & deterministic RBAC authorization gates."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from tanit_sense.core.config import settings
from tanit_sense.core.exceptions import TenantAuthorizationException
from tanit_sense.core.security import PlatformRole, decode_access_token
from tanit_sense.domain.actors import SubscriptionTier

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Verified actor identity and tenant boundary derived strictly from JWT claims."""

    user_id: UUID
    tenant_id: UUID
    role: PlatformRole
    subscription_tier: SubscriptionTier


async def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedPrincipal:
    """Authenticate Bearer JWT and derive tenant & role without trusting client payloads."""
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

    return AuthenticatedPrincipal(
        user_id=claims.sub,
        tenant_id=claims.tenant_id,
        role=claims.role,
        subscription_tier=claims.subscription_tier,
    )


def require_roles(
    *allowed_roles: PlatformRole,
) -> Callable[..., Coroutine[Any, Any, AuthenticatedPrincipal]]:
    """Build deterministic RBAC dependency enforcing role membership (non-LLM)."""

    async def _check_role(
        principal: AuthenticatedPrincipal = Depends(get_current_principal),
    ) -> AuthenticatedPrincipal:
        if principal.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(f"Role {principal.role.value} is not permitted to perform this operation"),
            )
        return principal

    return _check_role


def require_tanit_sense_subscription(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> AuthenticatedPrincipal:
    """Block STARTER tier from Tanit-Sense forecasting and purchasing endpoints."""
    if principal.subscription_tier == SubscriptionTier.STARTER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tanit-Sense requires PREMIUM or PREMIUM_TANITHUB subscription tier",
        )
    return principal
