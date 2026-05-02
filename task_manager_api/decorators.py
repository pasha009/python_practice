"""
Reusable async decorators for FastAPI endpoints.

Bugs to find:
  #1  retry_on_failure  — asyncio used but never imported
  #2  cache_endpoint    — cache key omits func.__name__, causing cross-endpoint collisions
"""
import functools
import logging
import time
from typing import Callable

logger = logging.getLogger(__name__)


def retry_on_failure(max_retries: int = 3, delay: float = 0.1):
    """Retry an async function up to *max_retries* extra times on any exception.

    Each subsequent wait doubles (exponential backoff).
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exc: Exception | None = None
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    last_exc = exc
                    logger.warning(
                        "Attempt %d/%d failed for %s: %s",
                        attempt + 1,
                        max_retries + 1,
                        func.__name__,
                        exc,
                    )
                    if attempt < max_retries:
                        # BUG #1: `asyncio` is referenced here but never imported at the
                        # top of this module.  Everything works fine on the happy path;
                        # the NameError only surfaces on the *first* real failure.
                        await asyncio.sleep(delay * (2 ** attempt))
            raise last_exc  # type: ignore[misc]
        return wrapper
    return decorator


def require_role(role: str):
    """Raise 403 if the injected `current_user` does not have the required role."""
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get("current_user")
            if current_user is None:
                from fastapi import HTTPException
                raise HTTPException(status_code=401, detail="Authentication required")
            if current_user.role != role:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=403,
                    detail=f"Role '{role}' required, got '{current_user.role}'",
                )
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def log_execution_time(func: Callable):
    """Log wall-clock time for every call to an async endpoint."""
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


def cache_endpoint(ttl: int = 60):
    """Cache the return value of an async endpoint for *ttl* seconds.

    The cache is local to the decorator instance (not shared across endpoints).
    """
    _store: dict[str, tuple] = {}

    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # BUG #2: The key is built only from kwargs values, without including
            # `func.__name__`.  Two different endpoints whose handlers share the same
            # parameter names (e.g. both accept `owner_id`) will collide and return
            # each other's stale responses.
            cache_key = str(sorted(kwargs.items()))

            if cache_key in _store:
                value, expiry = _store[cache_key]
                if time.time() < expiry:
                    logger.debug("Cache hit: %s", cache_key)
                    return value
                del _store[cache_key]

            result = await func(*args, **kwargs)
            _store[cache_key] = (result, time.time() + ttl)
            return result
        return wrapper
    return decorator
