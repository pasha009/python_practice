"""
Decorator Practice — Interview Prep
Run each section, read output, then try rewriting from memory.
"""

import functools
import time
from contextlib import contextmanager


# ─────────────────────────────────────────────
# 1. BASIC DECORATOR
# ─────────────────────────────────────────────
# Pattern: function -> wraps function -> returns wrapper

def shout(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        return result.upper()
    return wrapper

@shout
def greet(name):
    return f"hello, {name}"

print("=== 1. Basic ===")
print(greet("alice"))          # HELLO, ALICE
print(greet.__name__)          # greet  (not 'wrapper' — thanks to @wraps)

# WHY @functools.wraps matters:
def bad_decorator(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper  # no @wraps!

@bad_decorator
def my_func(): pass

print(my_func.__name__)  # 'wrapper' — broken. Breaks help(), logging, introspection.


# ─────────────────────────────────────────────
# 2. DECORATOR WITH ARGUMENTS (factory pattern)
# ─────────────────────────────────────────────
# Extra layer: outer function takes args, returns decorator

def repeat(n):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for _ in range(n):
                func(*args, **kwargs)
        return wrapper
    return decorator

@repeat(3)
def say(msg):
    print(f"  {msg}")

print("\n=== 2. Decorator with args ===")
say("hey")  # prints 3 times

# Mental model: @repeat(3) runs repeat(3) first → returns decorator → applied to say


# ─────────────────────────────────────────────
# 3. TIMING DECORATOR (practical example)
# ─────────────────────────────────────────────

def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"  {func.__name__} took {elapsed:.4f}s")
        return result
    return wrapper

@timer
def slow_sum(n):
    return sum(range(n))

print("\n=== 3. Timer ===")
slow_sum(1_000_000)


# ─────────────────────────────────────────────
# 4. CLASS-BASED DECORATOR
# ─────────────────────────────────────────────
# Use when you need state (e.g. call count)

class CountCalls:
    def __init__(self, func):
        functools.update_wrapper(self, func)  # equivalent of @wraps for classes
        self.func = func
        self.count = 0

    def __call__(self, *args, **kwargs):
        self.count += 1
        print(f"  call #{self.count}")
        return self.func(*args, **kwargs)

@CountCalls
def add(a, b):
    return a + b

print("\n=== 4. Class-based ===")
add(1, 2)
add(3, 4)
print(f"  total calls: {add.count}")  # 2


# ─────────────────────────────────────────────
# 5. CHAINING DECORATORS
# ─────────────────────────────────────────────
# Applied bottom-up: @b @a def f → b(a(f))

def bold(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return f"**{func(*args, **kwargs)}**"
    return wrapper

def italic(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return f"_{func(*args, **kwargs)}_"
    return wrapper

@bold       # applied second
@italic     # applied first
def title():
    return "hello"

print("\n=== 5. Chaining ===")
print(title())  # **_hello_**  — italic first, then bold wraps it


# ─────────────────────────────────────────────
# 6. BUILT-IN DECORATORS
# ─────────────────────────────────────────────

class Circle:
    def __init__(self, radius):
        self._radius = radius

    @property
    def area(self):                        # access like attribute: c.area
        return 3.14159 * self._radius ** 2

    @area.setter
    def area(self, value):                 # c.area = 50
        self._radius = (value / 3.14159) ** 0.5

    @classmethod
    def unit(cls):                         # alternate constructor
        return cls(radius=1)

    @staticmethod
    def shape_name():                      # no self/cls, just namespacing
        return "circle"

print("\n=== 6. Built-ins ===")
c = Circle(5)
print(f"  area: {c.area:.2f}")
c2 = Circle.unit()
print(f"  unit circle area: {c2.area:.2f}")
print(f"  shape: {Circle.shape_name()}")


# ─────────────────────────────────────────────
# 7. LRU_CACHE (memoization)
# ─────────────────────────────────────────────

@functools.lru_cache(maxsize=128)
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

print("\n=== 7. lru_cache ===")
print(f"  fib(35) = {fib(35)}")
print(f"  cache info: {fib.cache_info()}")
# fib.cache_clear() to reset

# WARNING: lru_cache requires hashable args. Fails on lists/dicts.


# ─────────────────────────────────────────────
# 8. CONTEXTMANAGER DECORATOR
# ─────────────────────────────────────────────
# Turns generator into context manager. yield = the "with" block runs here.

@contextmanager
def managed_resource(name):
    print(f"  acquiring {name}")
    try:
        yield name.upper()          # value bound to 'as' variable
    finally:
        print(f"  releasing {name}")  # runs even on exception

print("\n=== 8. contextmanager ===")
with managed_resource("db_connection") as res:
    print(f"  using {res}")


# ─────────────────────────────────────────────
# EXERCISES — try these from memory
# ─────────────────────────────────────────────
"""
EX 1: Write a decorator `@retry(times=3)` that retries a function
      up to N times if it raises an exception.

EX 2: Write a decorator `@validate_positive` that raises ValueError
      if any numeric argument is negative.

EX 3: Write a class-based decorator `@Memoize` that caches results
      (like lru_cache but without size limit).

EX 4: Chain @timer and @retry(times=2) on a function that randomly fails.
      Confirm order matters.
"""
