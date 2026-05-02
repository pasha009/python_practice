# Task Manager API — Debug Challenge

Async task management system. Five bugs are hidden across the codebase.

## Setup

```bash
pip install fastapi uvicorn
uvicorn main:app --reload
```

Docs: http://localhost:8000/docs

## Quick start

```bash
# Register a user
curl -s -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","email":"alice@example.com"}' | python3 -m json.tool

# Copy the returned id, then create a task
USER_ID="<paste id here>"

curl -s -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -H "X-User-Id: $USER_ID" \
  -d '{"title":"Write tests","priority":"high","tags":["dev"]}' | python3 -m json.tool

# Create medium and low tasks, then check sort order
curl -s "http://localhost:8000/tasks/by-priority" \
  -H "X-User-Id: $USER_ID" | python3 -m json.tool

# Batch create (watch background task logs)
curl -s -X POST http://localhost:8000/tasks/batch \
  -H "Content-Type: application/json" \
  -H "X-User-Id: $USER_ID" \
  -d '{"titles":["Task A","Task B","Task C"],"priority":"medium"}' | python3 -m json.tool
```

## Symptoms to investigate

| Symptom | Where to look |
|---|---|
| Priority endpoint returns wrong order | `services/task_service.py` |
| Batch notifications all log same task id | `routers/tasks.py` |
| Cached items never expire | `services/cache_service.py` |
| Error only appears when an operation actually fails | `decorators.py` |
| Two endpoints return each other's cached data | `decorators.py` |
