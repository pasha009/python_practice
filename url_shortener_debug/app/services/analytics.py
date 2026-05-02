"""Background analytics: shard-based top-N aggregation."""
from __future__ import annotations

import asyncio
from typing import Iterable

from app.services.shortener import Link, service


async def _top_shard(links: list[Link], n: int) -> list[Link]:
    await asyncio.sleep(0.001)
    if not links:
        # Some shards empty — caller should handle.
        raise ValueError("empty shard")
    return sorted(links, key=lambda l: l.hits, reverse=True)[:n]


def _shard(items: Iterable[Link], shards: int) -> list[list[Link]]:
    out: list[list[Link]] = [[] for _ in range(shards)]
    for i, item in enumerate(items):
        out[i % shards].append(item)
    return out


async def top_links(n: int = 10, shards: int = 4) -> list[Link]:
    all_links = await service.all_links()
    parts = _shard(all_links, shards)
    results = await asyncio.gather(
        *(_top_shard(p, n) for p in parts), return_exceptions=True
    )
    merged: list[Link] = []
    for r in results:
        merged.extend(r)  # type: ignore[arg-type]
    return sorted(merged, key=lambda l: l.hits, reverse=True)[:n]
