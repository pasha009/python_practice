"""Retry decorator with exponential backoff."""
from __future__ import annotations

import functools
import logging
import time
from typing import Callable

log = logging.getLogger(__name__)


def retry(times: int = 3, base_delay: float = 0.1):
    """Retry an async fn `times` times with exponential backoff."""

    def deco(fn: Callable) -> Callable:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            last: BaseException | None = None
            for attempt in range(times):
                try:
                    return await fn(*args, **kwargs)
                except Exception as e:
                    last = e
                    log.warning("attempt %s failed: %s", attempt, e)
                    time.sleep(base_delay * (2 ** attempt))
            assert last is not None
            raise last

        return wrapper

    return deco
