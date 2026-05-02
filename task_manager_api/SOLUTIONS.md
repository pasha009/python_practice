# Solutions — Task Manager API

---

## Bug 1 · `decorators.py` · `retry_on_failure` — missing import

**File:** `decorators.py`, inside `retry_on_failure`

**Problem:**
`asyncio.sleep(...)` is called without importing `asyncio`.  The happy path
never hits that line, so the bug is invisible until an actual exception occurs.
On first retry: `NameError: name 'asyncio' is not defined`.

**Fix:** Add `import asyncio` at the top of the module.

---

## Bug 2 · `decorators.py` · `cache_endpoint` — cache-key collision

**File:** `decorators.py`, `cache_endpoint` decorator

**Problem:**
```python
cache_key = str(sorted(kwargs.items()))
```
The key is built from kwargs values only, without including `func.__name__`.
Two endpoints that share parameter names (e.g. both accept `owner_id`) map to
the same key.  Whichever endpoint is called first "wins"; the second returns
the first one's stale cached response.

**Fix:**
```python
cache_key = f"{func.__name__}:{sorted(kwargs.items())}"
```

---

## Bug 3 · `services/cache_service.py` · time-clock mismatch

**File:** `services/cache_service.py`, `TTLCache.get` and `TTLCache.set`

**Problem:**
Expiry is stored as `time.time() + ttl` (Unix epoch, ~1.7 billion on modern
systems) but checked against `time.monotonic()` (seconds since boot, typically
in the thousands).  `monotonic < epoch` is almost always true, so the `> expiry`
condition never fires — nothing ever expires.

**Fix:** Use the same clock everywhere:
```python
# set
expiry = time.monotonic() + ttl
# get
if time.monotonic() > expiry:
```

---

## Bug 4 · `services/task_service.py` · string sort on enum values

**File:** `services/task_service.py`, `TaskService.get_by_priority`

**Problem:**
```python
return sorted(tasks, key=lambda t: t.priority, reverse=True)
```
`t.priority` is the raw string value of `TaskPriority` ("low", "medium",
"high").  Alphabetical reverse order is: **medium → low → high**.
Highest-priority tasks appear last instead of first.

**Fix:** Map to a numeric rank before sorting:
```python
_ORDER = {"high": 2, "medium": 1, "low": 0}
return sorted(tasks, key=lambda t: _ORDER[t.priority], reverse=True)
```
(The module-level `_PRIORITY_ORDER` dict is already defined — just use it.)

---

## Bug 5 · `routers/tasks.py` · lambda closure captures loop variable

**File:** `routers/tasks.py`, `create_batch`

**Problem:**
```python
for task in created:
    background_tasks.add_task(lambda: _notify_task_created(task.id, current_user.id))
```
Each lambda closes over the *name* `task`, not its current value.  By the time
the background tasks execute the loop has finished and `task` refers to the
last element of `created`.  All notifications fire with the same (last) task id.

**Fix:** Capture by value using a default argument:
```python
background_tasks.add_task(
    lambda t=task: _notify_task_created(t.id, current_user.id)
)
```
