# Solutions — Blog Platform API

---

## Bug 1 · `decorators.py` · `require_json` — exact Content-Type comparison

**File:** `decorators.py`, `require_json`

**Problem:**
```python
if content_type != "application/json":
```
Browsers and most HTTP clients append a charset:
`"application/json; charset=utf-8"`.  The exact equality check rejects every
such request with 415, even though the body is valid JSON.

**Fix:**
```python
if not content_type.startswith("application/json"):
```
Or parse with `content_type.split(";")[0].strip()` for strict compliance.

---

## Bug 2 · `services/cache_service.py` · off-by-one in LRU eviction

**File:** `services/cache_service.py`, `LRUCache.set`

**Problem:**
The new item is inserted *before* the capacity check, and the check uses `>`
instead of `>=`:
```python
self._cache[key] = value          # insert first
if len(self._cache) > self.capacity:   # then maybe evict
```
The cache holds `capacity + 1` items momentarily.  Under concurrent async
access (multiple coroutines entering `set` before any eviction runs inside the
lock) the store can grow even further.

**Fix:** Evict before inserting, with `>=`:
```python
if len(self._cache) >= self.capacity:
    self._cache.popitem(last=False)
self._cache[key] = value
```

---

## Bug 3 · `services/post_service.py` · missing `await` on `_save`

**File:** `services/post_service.py`, `PostService.update_post`

**Problem:**
```python
self._save(updated_post)   # coroutine created, never scheduled
```
`_save` is an `async def`.  Without `await`, Python creates a coroutine object
and immediately discards it.  The in-memory store is never updated.  The endpoint
returns 200 with the new data, but subsequent GETs return the original.
Python emits `RuntimeWarning: coroutine '_save' was never awaited` — easy to
miss in noisy logs.

**Fix:**
```python
await self._save(updated_post)
```

---

## Bug 4 · `models.py` · validator calls `.lower()` on `None`

**File:** `models.py`, `PostCreate.normalize_slug`

**Problem:**
```python
@validator("slug", pre=True, always=True)
def normalize_slug(cls, v, values):
    if v is None:
        title = values.get("title")
        return title.lower().replace(" ", "-").strip("-")  # title can be None
```
When the `title` field itself fails Pydantic validation, it is excluded from
`values`, so `values.get("title")` returns `None`.  Calling `None.lower()`
raises `AttributeError` instead of a clean validation error.

More commonly: callers routinely omit `slug` (it's Optional); if `title` has
any issue the stack trace surfaces from inside the validator.

**Fix:**
```python
if title is None:
    return ""
return title.lower().replace(" ", "-").strip("-")
```

---

## Bug 5 · `routers/posts.py` · negative `skip` on page 0

**File:** `routers/posts.py`, `list_posts`

**Problem:**
```python
page: int = Query(default=0, ge=0)
skip = (page - 1) * size
```
`page=0` → `skip = -1 * size`.  Python list slicing with a negative start
(`list[-n:]`) returns the last `n` elements.  So the "first page" silently
returns the most recently created posts rather than the oldest.  Page 1
accidentally works correctly (skip=0), creating an off-by-one that's hard to
notice without a large dataset.

**Fix (zero-indexed):**
```python
skip = page * size
```

**Fix (one-indexed, clearer for REST APIs):**
```python
page: int = Query(default=1, ge=1)
skip = (page - 1) * size
```
