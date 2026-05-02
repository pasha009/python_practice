from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI(title="Bookstore Debug")


class Book(BaseModel):
    id: Optional[int] = None
    title: str
    author: str
    price: float = Field(gt=0)
    stock: int = Field(ge=0)


class PurchaseRequest(BaseModel):
    quantity: int = Field(gt=0)


BOOKS: dict[int, Book] = {}
_next_id = 1


@app.post("/books", status_code=201)
def create_book(book: Book):
    global _next_id
    book.id = _next_id
    _next_id += 1
    BOOKS[book.id] = book
    # BUG 1: should return 201 Created, returns default 200
    return book


@app.get("/books")
def list_books(page: int = 1, size: int = 10):
    items = list(BOOKS.values())
    start = (page - 1) * size
    end = start + size
    return {"total": len(items), "items": items[start:end]}


@app.get("/books/{book_id}")
def get_book(book_id: int):
    book = BOOKS.get(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@app.delete("/books/{book_id}")
def delete_book(book_id: int):
    if book_id not in BOOKS:
        raise HTTPException(status_code=404, detail="Book not found")
    del BOOKS[book_id]
    return {"deleted": book_id}


@app.post("/books/{book_id}/purchase")
def purchase_book(book_id: int, req: PurchaseRequest):
    book = BOOKS.get(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if book.stock < req.quantity:
        raise HTTPException(status_code=400, detail="Not enough stock")
    book.stock -= req.quantity
    total = book.price * req.quantity
    return {"book_id": book_id, "quantity": req.quantity, "total": total}


@app.get("/books/search/")
def search_books(q: str):
    results = [b for b in BOOKS.values() if q.lower() in b.title.lower()]
    return {"count": len(results), "items": results}
