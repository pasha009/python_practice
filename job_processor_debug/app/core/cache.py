"""LRU cache helpers for the report endpoint."""
from __future__ import annotations

from functools import lru_cache


def cached_method(maxsize: int = 128):
    """Decorate a method so its result is LRU-cached per (self, *args)."""

    def deco(fn):
        return lru_cache(maxsize=maxsize)(fn)

    return deco
