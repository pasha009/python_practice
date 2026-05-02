# Bookstore Debug

Small FastAPI app. 5 easy bugs. Fix until tests pass.

## Run

```
pip install fastapi pydantic httpx pytest
pytest -v
```

## Endpoints

- `POST /books` — create book (should return 201)
- `GET /books?page=&size=` — paginated list
- `GET /books/{id}` — fetch one
- `DELETE /books/{id}` — delete, returns `{"deleted": id}`
- `POST /books/{id}/purchase` — body `{"quantity": n}`, decrements stock
- `GET /books/search/?q=` — case-insensitive title search

## Hints

Each failing test points at one bug. Read the test, run it, find the bug in `main.py`. Bugs are surface-level: wrong operator, missing return, off-by-one, wrong status code, missing `.lower()`.
