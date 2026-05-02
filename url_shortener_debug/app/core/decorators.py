"""Memoization decorator backed by TTLCache."""
from __future__ import annotations

import functools
import hashlib
import json
from typing import Callable

from .cache import cache


def _key(prefix: str, args: tuple, kwargs: dict) -> str:
    raw = json.dumps([args, sorted(kwargs.items())], default=str)
    return f"{prefix}:{hashlib.md5(raw.encode()).hexdigest()}"


def memoize(prefix: str, ttl: float = 60.0):
    """Cache function result under TTLCache. Works for sync and async."""

    def deco(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            key = _key(prefix, args, kwargs)
            hit = cache.get(key)
            if hit is not None:
                return hit
            value = fn(*args, **kwargs)
            cache.set(key, value, ttl=ttl)
            return value

        return wrapper

    return deco
