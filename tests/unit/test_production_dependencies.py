"""Fail-closed dependency selection for production purchasing."""

from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from tanit_sense.api.dependencies import (
    ResilientIdempotencyCache,
    get_idempotency_store,
    get_workflow_rate_limiter,
)
from tanit_sense.api.v1.approval import get_decision_principal
from tanit_sense.api.v1.workflow_execution import get_workflow_input_provider
from tanit_sense.application.workflow_execution import UnavailableWorkflowInputProvider
from tanit_sense.core.config import settings
from tanit_sense.core.security import PlatformRole, create_access_token
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.infrastructure.cache import RedisIdempotencyCache
from tanit_sense.infrastructure.rate_limit import (
    InMemoryWorkflowRateLimiter,
    RedisWorkflowRateLimiter,
)
from tanit_sense.simulation.poc_workflow_inputs import LocalPOCWorkflowInputProvider


def test_production_idempotency_never_uses_memory_fallback(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    get_idempotency_store.cache_clear()
    try:
        assert isinstance(get_idempotency_store(), RedisIdempotencyCache)
    finally:
        get_idempotency_store.cache_clear()


def test_development_can_use_resilient_poc_fallback(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    get_idempotency_store.cache_clear()
    try:
        assert isinstance(get_idempotency_store(), ResilientIdempotencyCache)
    finally:
        get_idempotency_store.cache_clear()


def test_workflow_rate_limit_requires_redis_when_deployed(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    get_workflow_rate_limiter.cache_clear()
    try:
        assert isinstance(get_workflow_rate_limiter(), RedisWorkflowRateLimiter)
    finally:
        get_workflow_rate_limiter.cache_clear()


def test_workflow_rate_limit_uses_memory_only_in_local_development(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    get_workflow_rate_limiter.cache_clear()
    try:
        assert isinstance(get_workflow_rate_limiter(), InMemoryWorkflowRateLimiter)
    finally:
        get_workflow_rate_limiter.cache_clear()


def test_poc_workflow_inputs_are_selected_only_for_development(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    get_workflow_input_provider.cache_clear()
    try:
        assert isinstance(get_workflow_input_provider(), UnavailableWorkflowInputProvider)
    finally:
        get_workflow_input_provider.cache_clear()

    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    get_workflow_input_provider.cache_clear()
    try:
        assert isinstance(get_workflow_input_provider(), LocalPOCWorkflowInputProvider)
    finally:
        get_workflow_input_provider.cache_clear()


@pytest.mark.asyncio
async def test_platform_admin_cannot_authorize_tenant_purchase() -> None:
    token = create_access_token(
        user_id=uuid4(),
        tenant_id=uuid4(),
        role=PlatformRole.PLATFORM_ADMIN,
        subscription_tier=SubscriptionTier.PREMIUM_TANITHUB,
        secret_key=settings.SECRET_KEY,
    )
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    with pytest.raises(HTTPException) as exc_info:
        await get_decision_principal(credentials)

    assert exc_info.value.status_code == 403
