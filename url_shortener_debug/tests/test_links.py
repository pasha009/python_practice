"""Tests that *should* pass once bugs fixed. Some currently fail; one is flaky."""
from __future__ import annotations

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services.shortener import ShortenerService


@pytest.mark.asyncio
async def test_shorten_and_resolve():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/shorten", json={"url": "https://example.com", "ttl_seconds": 60})
        code = r.json()["code"]
        r2 = await c.get(f"/r/{code}")
        assert r2.json()["url"].rstrip("/") == "https://example.com"


@pytest.mark.asyncio
async def test_resolve_caches_value_not_coroutine():
    """Repeated resolves should return Link, not a coroutine."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/shorten", json={"url": "https://example.org"})
        code = r.json()["code"]
        for _ in range(3):
            r2 = await c.get(f"/stats/{code}")
            assert r2.status_code == 200, r2.text


@pytest.mark.asyncio
async def test_hit_counter_persists_after_response():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/shorten", json={"url": "https://example.net"})
        code = r.json()["code"]
        for _ in range(5):
            await c.get(f"/r/{code}")
        await asyncio.sleep(0.1)  # let background tasks settle
        r3 = await c.get(f"/stats/{code}")
        assert r3.json()["hits"] == 5


def test_two_services_have_independent_stores():
    a = ShortenerService()
    b = ShortenerService()
    a._store["x"] = object()  # type: ignore[assignment]
    assert "x" not in b._store
