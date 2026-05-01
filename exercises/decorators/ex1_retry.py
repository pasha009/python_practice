"""
EX1: @retry(times, exceptions)

Write a decorator factory `retry` that retries a function up to `times`
times if it raises any exception in `exceptions` tuple.

Rules:
- If all retries fail, raise the LAST exception (don't swallow it)
- If exception raised is NOT in `exceptions`, don't retry — raise immediately
- Preserve function metadata with @functools.wraps

Expected output when running this file:
    attempt 1 failed
    attempt 2 failed
    attempt 3 succeeded: result
    immediate raise: forced error
"""

import functools


def retry(times, exceptions=(Exception,)):
    raise NotImplementedError


# ── test scaffold (don't modify) ──────────────────────────────────────────────
if __name__ == "__main__":
    call_count = 0

    @retry(times=3, exceptions=(ValueError,))
    def flaky():
        global call_count
        call_count += 1
        if call_count < 3:
            print(f"  attempt {call_count} failed")
            raise ValueError("not yet")
        print(f"  attempt {call_count} succeeded: result")
        return "result"

    flaky()

    @retry(times=3, exceptions=(ValueError,))
    def wrong_exception():
        raise RuntimeError("forced error")

    try:
        wrong_exception()
    except RuntimeError:
        print("  immediate raise: forced error")
