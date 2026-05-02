from typing import Annotated, List

from fastapi import APIRouter, Depends, Query

from dependencies import get_analytics_service
from services.analytics_service import AnalyticsService
from services.cache_service import lru_cache

router = APIRouter()


@router.get("/popular")
async def popular_posts(
    analytics: Annotated[AnalyticsService, Depends(get_analytics_service)],
    top_n: int = Query(default=10, ge=1, le=50),
    since_hours: int = Query(default=24, ge=1, le=720),
):
    cache_key = f"popular:{top_n}:{since_hours}"
    cached = await lru_cache.get(cache_key)
    if cached is not None:
        return {"source": "cache", "posts": cached}

    posts = await analytics.get_popular_posts(top_n=top_n, since_hours=since_hours)
    await lru_cache.set(cache_key, posts)
    return {"source": "live", "posts": posts}


@router.get("/views/{post_id}")
async def post_view_count(
    post_id: str,
    analytics: Annotated[AnalyticsService, Depends(get_analytics_service)],
    since_hours: int = Query(default=24, ge=1, le=720),
):
    count = await analytics.get_view_count(post_id, since_hours=since_hours)
    return {"post_id": post_id, "views": count, "since_hours": since_hours}


@router.post("/purge")
async def purge_old_analytics(
    analytics: Annotated[AnalyticsService, Depends(get_analytics_service)],
    older_than_hours: int = Query(default=168, ge=1),
):
    removed = await analytics.purge_old_views(older_than_hours=older_than_hours)
    return {"purged_records": removed}


@router.get("/cache/stats")
async def cache_stats():
    return {
        "size": lru_cache.size,
        "capacity": lru_cache.capacity,
        "hits": lru_cache.hits,
        "misses": lru_cache.misses,
        "hit_rate": round(lru_cache.hit_rate, 3),
    }
