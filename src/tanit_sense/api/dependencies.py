"""FastAPI dependency providers for tenant-scoped DB sessions and Redis locks."""

from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tanit_sense.api.auth import AuthenticatedPrincipal, get_current_principal
from tanit_sense.core.config import settings
from tanit_sense.infrastructure.cache import (
    IdempotencyStore,
    InMemoryIdempotencyCache,
    RedisIdempotencyCache,
)
from tanit_sense.infrastructure.db.session import (
    create_async_engine_from_url,
    create_session_factory,
    get_tenant_session,
)
from tanit_sense.infrastructure.rate_limit import (
    InMemoryWorkflowRateLimiter,
    RedisWorkflowRateLimiter,
    WorkflowRateLimiter,
)


class ResilientIdempotencyCache:
    """Wrapper that delegates to Redis when online, falling back to memory when Redis is offline."""

    def __init__(
        self,
        redis_cache: RedisIdempotencyCache,
        fallback: InMemoryIdempotencyCache,
    ) -> None:
        self._redis = redis_cache
        self._fallback = fallback

    async def acquire_lock(self, key: str, value: str, ttl_seconds: int = 86400) -> bool:
        try:
            return await self._redis.acquire_lock(key, value, ttl_seconds)
        except Exception:
            return await self._fallback.acquire_lock(key, value, ttl_seconds)

    async def release_lock_if_matches(self, key: str, value: str) -> bool:
        try:
            return await self._redis.release_lock_if_matches(key, value)
        except Exception:
            return await self._fallback.release_lock_if_matches(key, value)


@lru_cache(maxsize=1)
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Lazily initialize singleton asyncpg session factory."""
    engine = create_async_engine_from_url(settings.DATABASE_URL)
    return create_session_factory(engine)


@lru_cache(maxsize=1)
def get_idempotency_store() -> IdempotencyStore:
    """Use durable Redis in production; permit memory fallback only for local POC work."""
    redis_cache = RedisIdempotencyCache.from_url(settings.REDIS_URL)
    if settings.ENVIRONMENT.lower() in {"production", "staging"}:
        return redis_cache
    fallback = InMemoryIdempotencyCache()
    return ResilientIdempotencyCache(redis_cache, fallback)


@lru_cache(maxsize=1)
def get_workflow_rate_limiter() -> WorkflowRateLimiter:
    """Require Redis in deployed environments; local POC uses isolated memory state."""
    if settings.ENVIRONMENT.lower() in {"production", "staging"}:
        return RedisWorkflowRateLimiter.from_url(
            settings.REDIS_URL,
            limit=settings.WORKFLOW_RATE_LIMIT_REQUESTS,
            window_seconds=settings.WORKFLOW_RATE_LIMIT_WINDOW_SECONDS,
        )
    return InMemoryWorkflowRateLimiter(
        limit=settings.WORKFLOW_RATE_LIMIT_REQUESTS,
        window_seconds=settings.WORKFLOW_RATE_LIMIT_WINDOW_SECONDS,
    )


async def get_tenant_db_session(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> AsyncIterator[AsyncSession]:
    """Yield transaction-scoped DB session bound to authenticated JWT tenant_id (INV-03)."""
    async with get_tenant_session(session_factory, principal.tenant_id) as session:
        yield session
