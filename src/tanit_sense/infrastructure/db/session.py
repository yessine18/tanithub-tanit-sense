"""Async PostgreSQL session factory and fail-closed RLS tenant context setter."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def create_async_engine_from_url(database_url: str, *, echo: bool = False) -> AsyncEngine:
    """Create a pooled SQLAlchemy 2.x async engine."""
    return create_async_engine(database_url, echo=echo, pool_pre_ping=True)


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create an async session maker preserving attributes across commits."""
    return async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


async def set_tenant_context(session: AsyncSession, tenant_id: UUID) -> None:
    """Bind PostgreSQL transaction-local app.current_tenant_id safely via set_config."""
    await session.execute(
        text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
        {"tenant_id": str(tenant_id)},
    )


@asynccontextmanager
async def get_tenant_session(
    session_factory: async_sessionmaker[AsyncSession],
    tenant_id: UUID,
) -> AsyncIterator[AsyncSession]:
    """Open an active DB transaction scoped strictly to the verified tenant UUID."""
    async with session_factory() as session:
        async with session.begin():
            await set_tenant_context(session, tenant_id)
            yield session
