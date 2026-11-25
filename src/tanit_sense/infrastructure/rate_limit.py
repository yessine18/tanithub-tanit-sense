"""Tenant/user-scoped workflow execution rate limiting."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import UUID

import redis.asyncio as aioredis


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int


class WorkflowRateLimiter(Protocol):
    async def check(self, *, tenant_id: UUID, user_id: UUID) -> RateLimitDecision: ...


class RedisWorkflowRateLimiter:
    """Atomic fixed-window limiter; Redis failure is handled by the API fail-closed boundary."""

    def __init__(self, client: aioredis.Redis, *, limit: int, window_seconds: int) -> None:
        self._client = client
        self._limit = limit
        self._window_seconds = window_seconds

    @classmethod
    def from_url(
        cls,
        redis_url: str,
        *,
        limit: int,
        window_seconds: int,
    ) -> RedisWorkflowRateLimiter:
        client: aioredis.Redis = aioredis.from_url(redis_url, decode_responses=True)
        return cls(client, limit=limit, window_seconds=window_seconds)

    async def check(self, *, tenant_id: UUID, user_id: UUID) -> RateLimitDecision:
        key = f"tanit-sense:workflow-rate:{tenant_id}:{user_id}"
        lua = (
            "local count = redis.call('INCR', KEYS[1]); "
            "if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]); end; "
            "local ttl = redis.call('TTL', KEYS[1]); return {count, ttl};"
        )
        values = await self._client.eval(lua, 1, key, self._window_seconds)
        count = int(values[0])
        ttl = max(1, int(values[1]))
        return RateLimitDecision(
            allowed=count <= self._limit,
            limit=self._limit,
            remaining=max(0, self._limit - count),
            retry_after_seconds=0 if count <= self._limit else ttl,
        )


class InMemoryWorkflowRateLimiter:
    """Coroutine-safe local/test limiter; never selected for production or staging."""

    def __init__(self, *, limit: int, window_seconds: int) -> None:
        self._limit = limit
        self._window_seconds = window_seconds
        self._lock = asyncio.Lock()
        self._entries: dict[tuple[UUID, UUID], tuple[int, datetime]] = {}

    async def check(self, *, tenant_id: UUID, user_id: UUID) -> RateLimitDecision:
        now = datetime.now(UTC)
        key = (tenant_id, user_id)
        async with self._lock:
            count, expires_at = self._entries.get(
                key,
                (0, now + timedelta(seconds=self._window_seconds)),
            )
            if expires_at <= now:
                count = 0
                expires_at = now + timedelta(seconds=self._window_seconds)
            count += 1
            self._entries[key] = (count, expires_at)
        allowed = count <= self._limit
        retry_after = max(1, int((expires_at - now).total_seconds())) if not allowed else 0
        return RateLimitDecision(
            allowed=allowed,
            limit=self._limit,
            remaining=max(0, self._limit - count),
            retry_after_seconds=retry_after,
        )


__all__ = [
    "InMemoryWorkflowRateLimiter",
    "RateLimitDecision",
    "RedisWorkflowRateLimiter",
    "WorkflowRateLimiter",
]
