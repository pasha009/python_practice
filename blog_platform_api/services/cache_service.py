"""
LRU cache with a fixed capacity.

Bug to find:
  #2  Eviction runs *after* the new item is inserted, and the guard uses
      strict `>` rather than `>=`.  This means the store momentarily holds
      capacity + 1 items before eviction, and under concurrent async access
      (multiple coroutines inserting simultaneously before any eviction runs)
      the cache can grow beyond capacity.  Fix: check `>= self.capacity` and
      evict *before* inserting the new entry.
"""
import asyncio
import logging
from collections import OrderedDict
from typing import Any, Optional

logger = logging.getLogger(__name__)


class LRUCache:
    def __init__(self, capacity: int = 128):
        self.capacity = capacity
        self._cache: OrderedDict[str, Any] = OrderedDict()
        self._lock = asyncio.Lock()
        self.hits = 0
        self.misses = 0

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            if key not in self._cache:
                self.misses += 1
                return None
            self._cache.move_to_end(key)
            self.hits += 1
            return self._cache[key]

    async def set(self, key: str, value: Any) -> None:
        async with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                self._cache[key] = value
                return

            self._cache[key] = value
            self._cache.move_to_end(key)

            # BUG #2: eviction happens *after* insert with strict >, so the cache
            # holds capacity + 1 items at this point.  Under concurrent writes the
            # gap widens further.  Fix: move this block above the insert and use >=.
            if len(self._cache) > self.capacity:
                evicted_key, _ = self._cache.popitem(last=False)
                logger.debug("LRU evict: %s", evicted_key)

    async def delete(self, key: str) -> bool:
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    async def clear(self) -> None:
        async with self._lock:
            self._cache.clear()

    @property
    def size(self) -> int:
        return len(self._cache)

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0


lru_cache = LRUCache()
