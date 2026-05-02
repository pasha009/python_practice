# Answer key — url_shortener_debug

Spoilers. Try fix without read.

## 1. `app/core/cache.py` — TTL never expire

`set` store `time.time() * 1000` (ms). `get` compute `time.time() - created_ms` (s − ms). Difference always huge negative → `> ttl` always false → entries never expire. Symptom: stale URL after TTL.

Fix: drop the `* 1000`. Store seconds. (Or convert both to ms consistently.)

## 2. `app/core/decorators.py` — async fn wrapped in sync wrapper

`memoize` use single sync `wrapper`. When `fn` is async, `fn(*args, **kw)` return *coroutine object*; cache stores coroutine; subsequent hits return same already-awaited coroutine → `RuntimeError: cannot reuse already awaited coroutine` or returns `<coroutine ...>` to caller.

Fix: detect `asyncio.iscoroutinefunction(fn)`; provide separate `async def wrapper` that `await`s and caches the awaited value.

## 3. `app/core/ratelimit.py` — race in rate limiter

Read `self._hits[ip]`, prune, length-check happen *outside* lock; only the append run under lock. Concurrent requests all see same pre-prune count, all pass check, all append. Effective limit ≫ configured.

Fix: move entire read-modify-write inside `async with self._lock:`.

## 4. `app/services/shortener.py` — mutable default arg

`def __init__(self, store: dict = {})` — default dict evaluated once, shared across every `ShortenerService()` without explicit `store`. Two instances secretly alias the same store.

Fix: `store: dict | None = None` then `self._store = store if store is not None else {}`.

## 5. `app/services/analytics.py` — `gather(return_exceptions=True)` not inspected

Empty shards raise `ValueError`. `gather` returns the exception *object* in the list. Loop does `merged.extend(r)` which iterates a `ValueError` (`.args` tuple) — surprises, partial result, no error logged.

Fix: filter / re-raise. Or handle empty shard in `_top_shard` (return `[]`). Either: don't silently extend over exceptions.

## 6. `app/routers/links.py` — orphan `create_task`

`asyncio.create_task(...)` result discarded. Per docs, the loop only hold a *weak* reference; task may be GC'd before completion. Symptom: hit counter occasionally lose increments.

Fix: keep set of tasks (`background.add_task(...)` from `BackgroundTasks` is cleaner here, or maintain `app.state.bg_tasks: set[Task]` and `task.add_done_callback(bg_tasks.discard)`).

## Bonus pitfalls (not "bugs" but interview-worthy)

- `create` / `resolve` no lock → two concurrent `create` could in principle generate same `code` (token_urlsafe collision rare but real).
- `top_links` re-sort O(n log n) twice — fine, but candidate may suggest heapq merge.
- `memoize` `_key` use `json.dumps(default=str)` so two different objects with same `repr` collide.
