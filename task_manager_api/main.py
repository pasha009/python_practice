from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from routers import tasks, users
from services.cache_service import cache

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(name)s  %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await cache.clear()


app = FastAPI(
    title="Task Manager API",
    description="Debug challenge: 5 bugs hidden across async tasks, caching, and decorators.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
app.include_router(users.router, prefix="/users", tags=["users"])


@app.get("/health")
async def health():
    return {"status": "ok", "cache_entries": cache.size}
