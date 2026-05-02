# job_processor_debug

FastAPI async job queue. Submit jobs, worker pool processes, WebSocket streams status. Plenty wrong.

## Run

```
pip install fastapi uvicorn pytest pytest-asyncio httpx websockets
uvicorn app.main:app --reload
pytest -x
```

## Endpoints

- `POST /jobs` — submit `{"name": "...", "priority": 1, "deadline_seconds": 30, "payload": {...}}`
- `GET /jobs/{id}` — current state
- `GET /jobs` — list, filter by `?state=...`
- `WS /jobs/{id}/stream` — push state transitions
- `POST /jobs/{id}/cancel`
- `GET /report` — expensive aggregation (cached)

## Bug hunt

6 planted bugs. Reported symptoms:

1. Sometimes `priority` validator raise weird error referring to `deadline` not set.
2. WebSocket clients to `/jobs/{id}/stream` cause other endpoints to slow / stall during long jobs.
3. Cancelling a job sometimes also kill the *next* job that started after.
4. `/report` returns stale data after a job finishes; only reset on restart.
5. Two simultaneous clients to `/jobs` see different progress for the same job ID.
6. Retries observed even when transient backend already succeeded; double-write reported.

Find them.

## Files of interest

- `app/core/retry.py`
- `app/core/cache.py`
- `app/services/jobs.py`
- `app/workers/runner.py`
- `app/routers/jobs.py`
- `app/models.py`
