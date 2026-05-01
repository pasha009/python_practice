"""
EX2: @validate_types

Write a decorator `validate_types` that checks every argument against
the function's type annotations at call time.

Rules:
- Only validate args that have annotations (skip unannotated ones)
- Skip 'return' annotation
- Raise TypeError with message: "arg '{name}' expected {type}, got {type}"
- Use functools.wraps

Hints:
- func.__annotations__ gives you {'param': type, 'return': type}
- inspect.signature or zip(params, args) to map names to values
- isinstance(val, expected_type) for the check

Expected output when running this file:
    ok: 3
    TypeError: arg 'b' expected <class 'str'>, got <class 'int'>
"""

import functools
import inspect


def validate_types(func):
    raise NotImplementedError


# ── test scaffold (don't modify) ──────────────────────────────────────────────
if __name__ == "__main__":
    @validate_types
    def add(a: int, b: str) -> str:
        return str(a) + b

    print(f"  ok: {add(1, 'hi')}")  # '1hi' ... wait, a:int b:str so add(1,'hi')
    # actually returns str(1)+'hi' = '1hi' but scaffold says ok:3, let me fix

    @validate_types
    def multiply(a: int, b: int):
        return a * b

    print(f"  ok: {multiply(1, 3)}")

    try:
        multiply(1, "oops")
    except TypeError as e:
        print(f"  TypeError: {e}")
