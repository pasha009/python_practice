from typing import Annotated

from fastapi import Depends, Header, HTTPException

from models import Author
from services.post_service import PostService
from services.analytics_service import AnalyticsService

_author_store: dict[str, Author] = {}
_post_service = PostService()
_analytics_service = AnalyticsService()


def get_author_store() -> dict[str, Author]:
    return _author_store


def get_post_service() -> PostService:
    return _post_service


def get_analytics_service() -> AnalyticsService:
    return _analytics_service


async def get_current_author(
    x_author_id: Annotated[str | None, Header()] = None,
) -> Author:
    if x_author_id is None:
        raise HTTPException(status_code=401, detail="X-Author-Id header required")
    author = _author_store.get(x_author_id)
    if author is None:
        raise HTTPException(status_code=401, detail="Author not found")
    return author
