import functools
import time


def shout(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        ret = func(*args, **kwargs)
        return ret.upper()
    return wrapper

def repeats(n):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for _ in range(n):
                print(func(*args, **kwargs))
        return wrapper
    return decorator

def calm_down(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        ret = func(*args, **kwargs)
        return ret.lower()
    return wrapper

# @functools.lru_cache
@repeats(5)
@calm_down
@shout
def hello_world(a, c):
    # print(a, c)
    return "Hello World!"



hello_world(a="he", c="Hel")
# print(hello_world.__name__)
# print(hello_world.__qualname__)
# print(hello_world.__doc__)
# print(hello_world.__module__)
# print(hello_world.__wrapped__.__name__)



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



class CallCounter:
    def __init__(self, func):
        functools.update_wrapper(self, func)
        self.count = 0
        self.func = func

    def __call__(self, *args, **kwargs):
        self.count += 1
        return self.func(*args, **kwargs)


@CallCounter
def hw():
    print("H W")


for _ in range(3):
    hw()

print(hw.count)
