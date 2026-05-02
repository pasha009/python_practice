"""TTL cache for resolved short codes."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any


@dataclass
class _Entry:
    value: Any
    created_ms: float
    ttl_seconds: float


class TTLCache:
    def __init__(self, default_ttl: float = 60.0) -> None:
        self._store: dict[str, _Entry] = {}
        self._default_ttl = default_ttl

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        if time.time() - entry.created_ms > entry.ttl_seconds:
            del self._store[key]
            return None
        return entry.value

    def set(self, key: str, value: Any, ttl: float | None = None) -> None:
        self._store[key] = _Entry(
            value=value,
            created_ms=time.time() * 1000,
            ttl_seconds=ttl if ttl is not None else self._default_ttl,
        )

    def invalidate(self, key: str) -> None:
        self._store.pop(key, None)

    def __len__(self) -> int:
        return len(self._store)


cache = TTLCache(default_ttl=300.0)
