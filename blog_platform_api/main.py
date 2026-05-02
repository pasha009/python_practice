from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from routers import analytics, posts
from services.cache_service import lru_cache

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(name)s  %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await lru_cache.clear()


app = FastAPI(
    title="Blog Platform API",
    description="Debug challenge: 5 bugs hidden across models, caching, services, and routing.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(posts.router, prefix="/posts", tags=["posts"])
app.include_router(analytics.router, prefix="/analytics", tags=["analytics"])


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "cache_size": lru_cache.size,
        "cache_hit_rate": round(lru_cache.hit_rate, 3),
    }
