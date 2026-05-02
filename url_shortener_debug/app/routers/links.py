from __future__ import annotations

import asyncio

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, HttpUrl

from app.core.ratelimit import rate_limit_dep
from app.services.analytics import top_links
from app.services.shortener import service

router = APIRouter()


class ShortenIn(BaseModel):
    url: HttpUrl
    ttl_seconds: int = 3600


class ShortenOut(BaseModel):
    code: str


class StatsOut(BaseModel):
    code: str
    url: str
    hits: int


@router.post("/shorten", response_model=ShortenOut, dependencies=[Depends(rate_limit_dep)])
async def shorten(payload: ShortenIn) -> ShortenOut:
    link = await service.create(str(payload.url), ttl_seconds=payload.ttl_seconds)
    return ShortenOut(code=link.code)


@router.get("/r/{code}")
async def redirect(code: str) -> dict:
    link = await service.resolve(code)
    if not link:
        raise HTTPException(404, "not found")
    asyncio.create_task(service.increment_hits(code))
    return {"url": link.url}


@router.get("/stats/{code}", response_model=StatsOut)
async def stats(code: str) -> StatsOut:
    link = await service.resolve(code)
    if not link:
        raise HTTPException(404, "not found")
    return StatsOut(code=link.code, url=link.url, hits=link.hits)


@router.post("/bulk")
async def bulk(payload: list[ShortenIn], background: BackgroundTasks) -> list[ShortenOut]:
    async def one(p: ShortenIn) -> ShortenOut:
        link = await service.create(str(p.url), ttl_seconds=p.ttl_seconds)
        return ShortenOut(code=link.code)

    results = await asyncio.gather(*(one(p) for p in payload))
    return results


@router.get("/top")
async def top() -> list[StatsOut]:
    links = await top_links(n=10, shards=4)
    return [StatsOut(code=l.code, url=l.url, hits=l.hits) for l in links]
