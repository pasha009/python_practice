from fastapi.testclient import TestClient
import pytest
from main import app, BOOKS

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset():
    BOOKS.clear()
    import main
    main._next_id = 1
    yield


def _make(title="Dune", author="Herbert", price=10.0, stock=5):
    r = client.post("/books", json={"title": title, "author": author, "price": price, "stock": stock})
    return r


def test_create_returns_201():
    r = _make()
    assert r.status_code == 201
    assert r.json()["id"] == 1


def test_list_pagination():
    for i in range(15):
        _make(title=f"Book{i}")
    r = client.get("/books?page=1&size=10")
    data = r.json()
    assert data["total"] == 15
    assert len(data["items"]) == 10
    assert data["items"][0]["title"] == "Book0"


def test_delete_returns_payload():
    _make()
    r = client.delete("/books/1")
    assert r.status_code == 200
    assert r.json() == {"deleted": 1}


def test_purchase_insufficient_stock():
    _make(stock=2)
    r = client.post("/books/1/purchase", json={"quantity": 5})
    assert r.status_code == 400


def test_purchase_success():
    _make(price=10.0, stock=5)
    r = client.post("/books/1/purchase", json={"quantity": 3})
    assert r.status_code == 200
    assert r.json()["total"] == 30.0


def test_search_case_insensitive():
    _make(title="The Hobbit")
    r = client.get("/books/search/?q=hobbit")
    assert r.json()["count"] == 1
