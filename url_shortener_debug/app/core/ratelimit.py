"""Per-IP token bucket-ish rate limit. Async."""
from __future__ import annotations

import asyncio
import time
from collections import defaultdict

from fastapi import HTTPException, Request


class RateLimiter:
    def __init__(self, per_minute: int = 100) -> None:
        self.per_minute = per_minute
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def check(self, ip: str) -> None:
        now = time.time()
        window = 60.0
        hits = self._hits[ip]
        pruned = [t for t in hits if now - t < window]
        if len(pruned) >= self.per_minute:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        async with self._lock:
            pruned.append(now)
            self._hits[ip] = pruned


limiter = RateLimiter(per_minute=100)


async def rate_limit_dep(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    await limiter.check(ip)
