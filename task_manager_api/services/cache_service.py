"""
In-process TTL cache backed by a plain dict + asyncio lock.

Bug to find:
  #3  Expiry is stored as a wall-clock epoch (time.time()) but the expiry
      check compares against monotonic time (time.monotonic()).  On a typical
      machine time.monotonic() is measured from boot and is much smaller than
      the Unix epoch, so `time.monotonic() > expiry` is almost always False —
      meaning cached items effectively *never* expire.
"""
import asyncio
import logging
import time
from typing import Any, Optional

logger = logging.getLogger(__name__)


class TTLCache:
    def __init__(self, max_size: int = 1000):
        self._store: dict[str, tuple[Any, float]] = {}
        self._max_size = max_size
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            value, expiry = entry
            # BUG #3: expiry was written as `time.time() + ttl` (Unix epoch seconds,
            # e.g. ~1_700_000_060) but is compared here against time.monotonic()
            # (seconds since boot, e.g. ~3_600).  The condition is almost never True,
            # so entries never get evicted and the cache grows without bound.
            if time.monotonic() > expiry:
                del self._store[key]
                logger.debug("Cache expired: %s", key)
                return None
            return value

    async def set(self, key: str, value: Any, ttl: int = 60) -> None:
        async with self._lock:
            if len(self._store) >= self._max_size:
                oldest = next(iter(self._store))
                del self._store[oldest]
                logger.debug("Cache evicted oldest key: %s", oldest)
            expiry = time.time() + ttl  # stored as epoch — mismatches the check above
            self._store[key] = (value, expiry)
            logger.debug("Cache set: %s  ttl=%ds", key, ttl)

    async def delete(self, key: str) -> bool:
        async with self._lock:
            if key in self._store:
                del self._store[key]
                return True
            return False

    async def clear(self) -> None:
        async with self._lock:
            self._store.clear()

    @property
    def size(self) -> int:
        return len(self._store)


cache = TTLCache()
