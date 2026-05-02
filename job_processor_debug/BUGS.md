# Answer key — job_processor_debug

Spoilers below.

## 1. `app/models.py` — validator order / `values` dict access

Pydantic v1 `@validator` run in field declaration order. `priority` declared *before* `deadline_seconds`, but its validator reads `values["deadline_seconds"]`. At time of run, `deadline_seconds` not yet validated → not in `values` → `KeyError`.

Fix: either reorder fields (`deadline_seconds` first), use `values.get("deadline_seconds")` with sane default, or move check into a root/model validator. Best: model_validator after both fields present.

## 2. `app/routers/jobs.py` — WebSocket busy-loop

`while True: if not q.empty(): ...` no `await asyncio.sleep` and no `await q.get()`. Loop spin synchronously, starve event loop. Other endpoints stall.

Fix: `msg = await q.get()` (blocks until next message). Drop the `q.empty()` poll.

## 3. `app/routers/jobs.py` — `_active.popitem()` cancels arbitrary job

`popitem()` on a dict pops *some* entry (insertion-order LIFO on modern Python). Not necessarily `job_id`. Cancel sometimes evict the wrong active task ref (and worse, `task.cancel()` fired on the right task, but `_active` map now miss other jobs → leak/confused state).

Fix: `_active.pop(job_id, None)`.

## 4. `app/core/cache.py` + `app/services/jobs.py` — `lru_cache` on bound method

`@lru_cache` on `JobService.report` keys on `(self, bucket)`. Self never re-hashed when underlying state mutates → stale `counts` after jobs finish. Also: holds reference to `self` indefinitely → potential leak across test fixtures.

Fix: don't `lru_cache` instance methods. Either invalidate on state transitions, use a small internal `dict` cache keyed by `(bucket, generation_counter)` bumped on every transition, or just compute it (it's O(n)).

## 5. `app/services/jobs.py` — `Depends(get_job_service)` returns new instance per call

`get_job_service()` builds a fresh `JobService()` each request. State (jobs dict, subscribers) does not persist across requests. Submit on request A, GET on request B → 404.

Fix: module-level singleton `_svc = JobService()` and `def get_job_service() -> JobService: return _svc`. Or attach to `app.state` in lifespan.

(This bug masks others during testing — fix it first.)

## 6. `app/core/retry.py` — `time.sleep` in async + `except Exception` too broad

Two issues:
- `time.sleep(...)` blocks event loop during backoff (must be `await asyncio.sleep`).
- `except Exception` catches *everything* including success-then-late-failures from caller-side cancellation paths; combined with `time.sleep` which delays `CancelledError` propagation, retries can fire after the underlying op already succeeded → the "double-write" symptom.

Fix: `await asyncio.sleep(...)`. Catch a narrower exception type (or accept that retry catches `Exception` but propagate `asyncio.CancelledError` explicitly: `except asyncio.CancelledError: raise` first). Better: parametrize retry-able exception class.

## Bonus

- `_do_step` is decorated `@retry`, but `random.random() < 0.15` per attempt means cumulative success very high — debug-friendly. Watch for retried side-effects when fixing #6.
- `Job.subscribers` mutated from worker without lock — fine in single-loop, fragile if run on multiple workers.
- `cancel_job` doesn't `await task` — caller can't observe final state synchronously.
