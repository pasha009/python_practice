# url_shortener_debug

FastAPI async URL shortener for debugging practice. Code looks reasonable. It is not.

## Run

```
pip install fastapi uvicorn pytest pytest-asyncio httpx
uvicorn app.main:app --reload
pytest -x
```

## Endpoints

- `POST /shorten` — body `{"url": "...", "ttl_seconds": 3600}` → `{"code": "..."}`
- `GET /r/{code}` — redirect, increment hit count
- `GET /stats/{code}` — hit count + meta
- `GET /top` — top 10 by hits (uses gather across shards)
- `POST /bulk` — list of urls, processed concurrently

## Bug hunt

There are 6 planted bugs. Symptoms users may report:

1. Under load, cache hit-rate way lower than expected. Sometimes same code hits DB twice.
2. Rate limiter lets ~110 req/min through when limit is 100.
3. `/top` sometimes returns fewer than expected entries with no error logged.
4. `/bulk` endpoint occasionally responds before background hit-counter increments persist.
5. Two `ShortenerService` instances share state they should not.
6. Cached lookups return `<coroutine object ...>` in logs instead of values.

Find them. Fix root cause, not symptom.

## Files of interest

- `app/core/cache.py`
- `app/core/decorators.py`
- `app/core/ratelimit.py`
- `app/services/shortener.py`
- `app/services/analytics.py`
- `app/routers/links.py`
