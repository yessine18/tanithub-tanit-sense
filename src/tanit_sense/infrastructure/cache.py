"""Redis atomic SETNX idempotency locking service and in-memory test equivalent (INV-08)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Protocol

import redis.asyncio as aioredis


class IdempotencyStore(Protocol):
    """Protocol for 24-hour atomic idempotency locks on purchasing actions."""

    async def acquire_lock(self, key: str, value: str, ttl_seconds: int = 86400) -> bool:
        """Atomically acquire lock key only if absent; return True iff acquired."""
        ...

    async def release_lock_if_matches(self, key: str, value: str) -> bool:
        """Release key only when caller owns matching value (pre-dispatch abort only)."""
        ...


class RedisIdempotencyCache:
    """Production Redis SETNX idempotency cache with 24-hour expiration."""

    def __init__(self, client: aioredis.Redis) -> None:
        self._client = client

    @classmethod
    def from_url(cls, redis_url: str) -> RedisIdempotencyCache:
        """Instantiate cache wrapper from configured Redis URL."""
        client: aioredis.Redis = aioredis.from_url(redis_url, decode_responses=True)
        return cls(client)

    async def acquire_lock(self, key: str, value: str, ttl_seconds: int = 86400) -> bool:
        """Acquire atomic lock via SET ... NX EX <ttl_seconds>."""
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        acquired = await self._client.set(key, value, nx=True, ex=ttl_seconds)
        return bool(acquired)

    async def release_lock_if_matches(self, key: str, value: str) -> bool:
        """Compare-and-delete Lua guard so a caller never deletes another caller's lock."""
        lua = (
            "if redis.call('get', KEYS[1]) == ARGV[1] then "
            "return redis.call('del', KEYS[1]) else return 0 end"
        )
        deleted = await self._client.eval(lua, 1, key, value)
        return bool(deleted)


class InMemoryIdempotencyCache:
    """Thread/coroutine-safe atomic SETNX lock store for offline unit & race testing."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._entries: dict[str, tuple[str, datetime]] = {}

    async def acquire_lock(self, key: str, value: str, ttl_seconds: int = 86400) -> bool:
        """Atomically insert key if absent or expired."""
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        now = datetime.now(UTC)
        async with self._lock:
            existing = self._entries.get(key)
            if existing is not None and existing[1] > now:
                return False
            self._entries[key] = (value, now + timedelta(seconds=ttl_seconds))
            return True

    async def release_lock_if_matches(self, key: str, value: str) -> bool:
        """Release lock only if currently held by matching value."""
        async with self._lock:
            existing = self._entries.get(key)
            if existing is not None and existing[0] == value:
                del self._entries[key]
                return True
            return False
