"""FastAPI dependency providers for tenant-scoped DB sessions and Redis locks."""

from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tanit_sense.api.auth import AuthenticatedPrincipal, get_current_principal
from tanit_sense.core.config import settings
from tanit_sense.infrastructure.cache import IdempotencyStore, RedisIdempotencyCache
from tanit_sense.infrastructure.db.session import (
    create_async_engine_from_url,
    create_session_factory,
    get_tenant_session,
)


@lru_cache(maxsize=1)
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Lazily initialize singleton asyncpg session factory."""
    engine = create_async_engine_from_url(settings.DATABASE_URL)
    return create_session_factory(engine)


@lru_cache(maxsize=1)
def get_idempotency_store() -> IdempotencyStore:
    """Lazily initialize singleton Redis SETNX idempotency store."""
    return RedisIdempotencyCache.from_url(settings.REDIS_URL)


async def get_tenant_db_session(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> AsyncIterator[AsyncSession]:
    """Yield transaction-scoped DB session bound to authenticated JWT tenant_id (INV-03)."""
    async with get_tenant_session(session_factory, principal.tenant_id) as session:
        yield session
