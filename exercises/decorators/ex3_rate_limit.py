"""
EX3: Class-based @RateLimit(max_calls, period_seconds)

Write a class-based decorator `RateLimit` that allows at most `max_calls`
calls within any `period_seconds` window. If limit exceeded, raise RuntimeError.

Rules:
- Store call timestamps on the instance (use a list)
- On each call: drop timestamps older than period_seconds, then check count
- Raise RuntimeError("rate limit exceeded") if at limit
- Use functools.update_wrapper

This forces class-based decorator with mutable state — can't do it cleanly
with a simple closure.

Expected output when running this file:
    call 1 ok
    call 2 ok
    RuntimeError: rate limit exceeded
"""

import functools
import time


class RateLimit:
    def __init__(self, max_calls, period_seconds):
        raise NotImplementedError

    def __call__(self, *args, **kwargs):
        raise NotImplementedError


# ── test scaffold (don't modify) ──────────────────────────────────────────────
if __name__ == "__main__":
    @RateLimit(max_calls=2, period_seconds=5)
    def fetch():
        return "data"

    print(f"  call 1 ok: {fetch()}")
    print(f"  call 2 ok: {fetch()}")

    try:
        fetch()
    except RuntimeError as e:
        print(f"  RuntimeError: {e}")
