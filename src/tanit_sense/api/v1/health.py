"""Liveness and active dependency-readiness probes."""

from __future__ import annotations

import asyncio
from typing import Protocol

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text

from tanit_sense.api.dependencies import get_session_factory
from tanit_sense.core.config import settings

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    status: str
    database: str
    redis: str


class ReadinessProbe(Protocol):
    async def check(self) -> ReadinessResponse: ...


class ProductionReadinessProbe:
    """Actively check required quantitative dependencies without exposing error details."""

    async def _database_ready(self) -> bool:
        try:
            async with asyncio.timeout(settings.READINESS_TIMEOUT_SECONDS):
                session_factory = get_session_factory()
                async with session_factory() as session:
                    await session.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    async def _redis_ready(self) -> bool:
        client: aioredis.Redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        try:
            async with asyncio.timeout(settings.READINESS_TIMEOUT_SECONDS):
                return bool(await client.ping())
        except Exception:
            return False
        finally:
            await client.aclose()

    async def check(self) -> ReadinessResponse:
        database_ready, redis_ready = await asyncio.gather(
            self._database_ready(), self._redis_ready()
        )
        ready = database_ready and redis_ready
        return ReadinessResponse(
            status="ready" if ready else "not_ready",
            database="ready" if database_ready else "unavailable",
            redis="ready" if redis_ready else "unavailable",
        )


def get_readiness_probe() -> ReadinessProbe:
    return ProductionReadinessProbe()


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    """Liveness proves only that the API process can answer requests."""
    return HealthResponse(
        status="healthy",
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
    )


@router.get("/health/ready", response_model=ReadinessResponse)
async def get_readiness(
    response: Response,
    probe: ReadinessProbe = Depends(get_readiness_probe),
) -> ReadinessResponse:
    """Return 503 unless PostgreSQL and durable Redis locking are both reachable."""
    result = await probe.check()
    if result.status != "ready":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
