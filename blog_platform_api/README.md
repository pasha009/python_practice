# Blog Platform API — Debug Challenge

Blog with posts, authors, view tracking, and an LRU cache. Five bugs hidden.

## Setup

```bash
pip install fastapi uvicorn
uvicorn main:app --reload
```

Docs: http://localhost:8000/docs

## Quick start

```bash
# Register an author
curl -s -X POST http://localhost:8000/posts/authors \
  -H "Content-Type: application/json" \
  -d '{"name":"Bob","email":"bob@example.com"}' | python3 -m json.tool

AUTHOR_ID="<paste id here>"

# Create a post (omit slug to trigger auto-generation)
curl -s -X POST http://localhost:8000/posts \
  -H "Content-Type: application/json" \
  -H "X-Author-Id: $AUTHOR_ID" \
  -d '{"title":"Hello World","content":"First post.","published":true}' \
  | python3 -m json.tool

POST_ID="<paste id here>"

# Try updating it, then GET it — do changes persist?
curl -s -X PUT "http://localhost:8000/posts/$POST_ID" \
  -H "Content-Type: application/json" \
  -H "X-Author-Id: $AUTHOR_ID" \
  -d '{"title":"Hello World (edited)"}' | python3 -m json.tool

curl -s "http://localhost:8000/posts/$POST_ID" | python3 -m json.tool

# Pagination: what does page=0 return?
curl -s "http://localhost:8000/posts?page=0&size=5" | python3 -m json.tool
curl -s "http://localhost:8000/posts?page=1&size=5" | python3 -m json.tool

# Try a client that sends charset in Content-Type
curl -s -X POST http://localhost:8000/posts \
  -H "Content-Type: application/json; charset=utf-8" \
  -H "X-Author-Id: $AUTHOR_ID" \
  -d '{"title":"Charset test","content":"body","published":false}' \
  | python3 -m json.tool
```

## Symptoms to investigate

| Symptom | Where to look |
|---|---|
| POST with charset in Content-Type returns 415 | `decorators.py` |
| LRU cache holds more items than its capacity | `services/cache_service.py` |
| Updates return 200 but GET still shows old data | `services/post_service.py` |
| Omitting `slug` field raises 500 AttributeError | `models.py` |
| `page=0` returns wrong posts | `routers/posts.py` |
