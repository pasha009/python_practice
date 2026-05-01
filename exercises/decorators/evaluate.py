"""
Run: python3 evaluate.py
Imports each exercise and runs assertions. Shows PASS/FAIL per exercise.
"""

import sys
import time
import traceback


def run(name, fn):
    try:
        fn()
        print(f"  [PASS] {name}")
    except NotImplementedError:
        print(f"  [SKIP] {name} — not implemented yet")
    except AssertionError as e:
        print(f"  [FAIL] {name} — {e}")
    except Exception as e:
        print(f"  [FAIL] {name} — unexpected {type(e).__name__}: {e}")
        traceback.print_exc()


# ─── EX1: retry ───────────────────────────────────────────────────────────────
def test_ex1():
    from ex1_retry import retry

    # retries on matching exception
    attempts = []
    @retry(times=3, exceptions=(ValueError,))
    def flaky():
        attempts.append(1)
        if len(attempts) < 3:
            raise ValueError("not yet")
        return "ok"

    result = flaky()
    assert result == "ok", f"expected 'ok', got {result!r}"
    assert len(attempts) == 3, f"expected 3 attempts, got {len(attempts)}"

    # raises immediately on non-matching exception
    @retry(times=3, exceptions=(ValueError,))
    def wrong():
        raise RuntimeError("stop")

    calls = []
    try:
        wrong()
        assert False, "should have raised"
    except RuntimeError:
        pass  # correct

    # exhausts retries and raises last exception
    @retry(times=2, exceptions=(ValueError,))
    def always_fails():
        raise ValueError("always")

    try:
        always_fails()
        assert False, "should have raised"
    except ValueError as e:
        assert str(e) == "always"

    # preserves __name__
    @retry(times=1)
    def named_func(): pass
    assert named_func.__name__ == "named_func", f"__name__ broken: {named_func.__name__}"


# ─── EX2: validate_types ──────────────────────────────────────────────────────
def test_ex2():
    from ex2_validate_types import validate_types

    @validate_types
    def multiply(a: int, b: int):
        return a * b

    assert multiply(2, 3) == 6

    try:
        multiply(2, "x")
        assert False, "should have raised TypeError"
    except TypeError as e:
        assert "b" in str(e), f"error should mention param name 'b': {e}"

    # unannotated args pass through freely
    @validate_types
    def loose(a, b: int):
        return b

    assert loose("anything", 5) == 5

    try:
        loose("anything", "not_int")
        assert False, "should have raised TypeError"
    except TypeError:
        pass

    # return annotation ignored
    @validate_types
    def with_return(a: int) -> str:
        return a  # returns int, but return not validated

    assert with_return(1) == 1

    # preserves __name__
    assert multiply.__name__ == "multiply"


# ─── EX3: rate limit ──────────────────────────────────────────────────────────
def test_ex3():
    from ex3_rate_limit import RateLimit

    @RateLimit(max_calls=2, period_seconds=5)
    def fetch():
        return "data"

    assert fetch() == "data"
    assert fetch() == "data"

    try:
        fetch()
        assert False, "should have raised RuntimeError"
    except RuntimeError as e:
        assert "rate limit" in str(e).lower(), f"wrong error message: {e}"

    # separate decorated functions have independent state
    @RateLimit(max_calls=1, period_seconds=5)
    def other():
        return "other"

    assert other() == "other"

    try:
        other()
        assert False, "should have raised"
    except RuntimeError:
        pass


# ─── EX4: chain order ─────────────────────────────────────────────────────────
def test_ex4():
    from ex4_chain_order import uppercase, exclaim

    @uppercase
    @exclaim
    def greet_a():
        return "hello"

    @exclaim
    @uppercase
    def greet_b():
        return "hello"

    # @uppercase(@exclaim(hello)) → exclaim first → "hello!" → uppercase → "HELLO!"
    assert greet_a() == "HELLO!", f"got {greet_a()!r}"

    # @exclaim(@uppercase(hello)) → uppercase first → "HELLO" → exclaim → "HELLO!"
    assert greet_b() == "HELLO!", f"got {greet_b()!r}"

    # both same result here, but intermediate differs — test intermediates
    @uppercase
    def just_upper():
        return "hello"
    assert just_upper() == "HELLO"

    @exclaim
    def just_exclaim():
        return "hello"
    assert just_exclaim() == "hello!"


# ─── EX5: context + decorator ─────────────────────────────────────────────────
def test_ex5():
    from ex5_context_decorator import managed_transaction, transactional
    import io
    from contextlib import redirect_stdout

    # clean path
    buf = io.StringIO()
    with redirect_stdout(buf):
        with managed_transaction() as txn:
            txn['log'].append('x')
    out = buf.getvalue()
    assert "BEGIN" in out, "missing BEGIN"
    assert "COMMIT" in out, "missing COMMIT"
    assert "ROLLBACK" not in out

    # exception path — suppresses exception
    buf = io.StringIO()
    with redirect_stdout(buf):
        with managed_transaction() as txn:
            raise ValueError("oops")
    out = buf.getvalue()
    assert "ROLLBACK" in out, "missing ROLLBACK"
    assert "oops" in out, "error message missing from ROLLBACK"
    assert "COMMIT" not in out

    # transactional decorator
    results = []
    @transactional
    def work(x, txn):
        txn['log'].append(x)
        results.append(txn['log'][:])

    buf = io.StringIO()
    with redirect_stdout(buf):
        work("step")
    assert results == [["step"]], f"got {results}"
    out = buf.getvalue()
    assert "BEGIN" in out and "COMMIT" in out


# ─── run all ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    sys.path.insert(0, ".")
    print("Evaluating decorator exercises...\n")
    run("EX1 — retry", test_ex1)
    run("EX2 — validate_types", test_ex2)
    run("EX3 — RateLimit class decorator", test_ex3)
    run("EX4 — chain order", test_ex4)
    run("EX5 — contextmanager + transactional", test_ex5)
    print()
