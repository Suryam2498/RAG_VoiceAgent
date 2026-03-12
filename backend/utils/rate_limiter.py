from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque

from fastapi import HTTPException, Request
from redis import Redis

from config import settings


class RateLimiter:
    def __init__(self) -> None:
        self._memory_hits: dict[str, Deque[float]] = defaultdict(deque)
        self._redis: Redis | None = None
        try:
            self._redis = Redis.from_url(settings.redis_url, decode_responses=True)
            self._redis.ping()
        except Exception:
            self._redis = None

    def _limit_memory(self, key: str, max_hits: int) -> None:
        now = time.time()
        window_start = now - 60
        bucket = self._memory_hits[key]
        while bucket and bucket[0] < window_start:
            bucket.popleft()
        if len(bucket) >= max_hits:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        bucket.append(now)

    def _limit_redis(self, key: str, max_hits: int) -> None:
        assert self._redis is not None
        value = self._redis.incr(key)
        if value == 1:
            self._redis.expire(key, 60)
        if value > max_hits:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")

    def check(self, client_key: str) -> None:
        max_hits = max(1, settings.rate_limit_per_minute)
        key = f"ratelimit:{client_key}"

        if self._redis:
            self._limit_redis(key, max_hits)
            return

        self._limit_memory(key, max_hits)


_rate_limiter = RateLimiter()


def rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    _rate_limiter.check(client)
