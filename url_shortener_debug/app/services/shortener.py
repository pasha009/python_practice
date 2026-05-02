"""Shortener service. Simulates async DB with asyncio.sleep."""
from __future__ import annotations

import asyncio
import secrets
from dataclasses import dataclass, field

from app.core.decorators import memoize


@dataclass
class Link:
    code: str
    url: str
    ttl_seconds: int = 3600
    hits: int = 0


class ShortenerService:
    def __init__(self, store: dict[str, Link] = {}) -> None:
        self._store = store

    async def create(self, url: str, ttl_seconds: int = 3600) -> Link:
        await asyncio.sleep(0.005)  # simulate DB write
        code = secrets.token_urlsafe(5)
        link = Link(code=code, url=url, ttl_seconds=ttl_seconds)
        self._store[code] = link
        return link

    @memoize(prefix="resolve", ttl=300.0)
    async def resolve(self, code: str) -> Link | None:
        await asyncio.sleep(0.010)  # simulate DB read
        return self._store.get(code)

    async def increment_hits(self, code: str) -> None:
        await asyncio.sleep(0.002)
        link = self._store.get(code)
        if link is not None:
            link.hits += 1

    async def all_links(self) -> list[Link]:
        await asyncio.sleep(0.001)
        return list(self._store.values())


service = ShortenerService()
