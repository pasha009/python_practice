from __future__ import annotations

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models import JobIn


@pytest.mark.asyncio
async def test_submit_and_observe():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/jobs", json={"name": "x", "priority": 5, "deadline_seconds": 30})
        assert r.status_code == 200, r.text
        jid = r.json()["id"]
        # The same id should be visible to another GET — even from a different request.
        r2 = await c.get(f"/jobs/{jid}")
        assert r2.status_code == 200, r2.text


@pytest.mark.asyncio
async def test_short_deadline_validation_message():
    """Validator should clearly say short deadline needs high priority."""
    JobIn(name="x", priority=8, deadline_seconds=2)  # ok
    with pytest.raises(Exception) as ei:
        JobIn(name="x", priority=2, deadline_seconds=2)
    assert "priority" in str(ei.value).lower() or "deadline" in str(ei.value).lower()


@pytest.mark.asyncio
async def test_report_reflects_completed_jobs():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/jobs", json={"name": "x"})
        jid = r.json()["id"]
        await asyncio.sleep(0.6)
        rep = await c.get("/report")
        assert rep.json()["total"] >= 1
