"""
Reusable decorators for the blog platform.

Bug to find:
  #1  require_json compares the full Content-Type header value with the string
      "application/json" using ==.  Any client that sends a charset directive
      (e.g. "application/json; charset=utf-8") gets a 415 rejection even though
      the body is valid JSON.  Most HTTP clients and browsers include charset.
      Fix: use .startswith("application/json") or split on ";" first.
"""
import asyncio
import functools
import logging
import time
from typing import Callable

from fastapi import Request

logger = logging.getLogger(__name__)

_rate_counters: dict[str, tuple[int, float]] = {}
_RATE_WINDOW = 60.0


def require_json(func: Callable):
    """Reject requests whose Content-Type is not application/json."""
    @functools.wraps(func)
    async def wrapper(request: Request, *args, **kwargs):
        content_type = request.headers.get("content-type", "")
        # BUG #1: exact equality check.  "application/json; charset=utf-8" != "application/json"
        # so well-behaved clients are incorrectly rejected with 415.
        if content_type != "application/json":
            from fastapi import HTTPException
            raise HTTPException(
                status_code=415,
                detail=f"Content-Type must be application/json, got '{content_type}'",
            )
        return await func(request, *args, **kwargs)
    return wrapper


def rate_limit(max_calls: int = 60, window: float = _RATE_WINDOW):
    """Sliding-window rate limiter keyed on X-Author-Id (falls back to client host)."""
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(request: Request, *args, **kwargs):
            client_key = request.headers.get("x-author-id") or (
                request.client.host if request.client else "unknown"
            )
            now = time.time()
            count, window_start = _rate_counters.get(client_key, (0, now))
            if now - window_start > window:
                count, window_start = 0, now
            count += 1
            _rate_counters[client_key] = (count, window_start)
            if count > max_calls:
                from fastapi import HTTPException
                raise HTTPException(status_code=429, detail="Rate limit exceeded")
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator


def log_execution_time(func: Callable):
    """Log wall-clock execution time for async endpoints."""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            result = await func(*args, **kwargs)
            logger.info("%.3fs  OK   %s", time.perf_counter() - start, func.__name__)
            return result
        except Exception:
            logger.error("%.3fs  ERR  %s", time.perf_counter() - start, func.__name__)
            raise
    return wrapper
