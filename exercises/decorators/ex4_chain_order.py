"""
EX4: Decorator chaining — order analysis

Two decorators are given: @uppercase and @exclaim.
Your job:

PART A: Implement both decorators.
PART B: Fill in the expected output comments below — BEFORE running.
PART C: Run it. If you were wrong, write WHY in a comment.

Rules:
- uppercase: converts return value to uppercase string
- exclaim: appends "!" to return value string
- Both must use @functools.wraps
- Both must return the modified value (not print it)
"""

import functools


def uppercase(func):
    raise NotImplementedError


def exclaim(func):
    raise NotImplementedError


# ── predict output BEFORE running ─────────────────────────────────────────────
@uppercase
@exclaim
def greet_a():
    return "hello"

# greet_a() output: ???   ← fill this in


@exclaim
@uppercase
def greet_b():
    return "hello"

# greet_b() output: ???   ← fill this in


# ── test scaffold (don't modify) ──────────────────────────────────────────────
if __name__ == "__main__":
    print(f"  @uppercase @exclaim: {greet_a()}")
    print(f"  @exclaim @uppercase: {greet_b()}")
