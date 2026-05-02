"""
Post CRUD + pagination endpoints.

Bug to find:
  #5  The `page` query parameter defaults to 0 (zero-indexed).
      skip is calculated as `(page - 1) * size`, so page=0 yields skip=-size,
      which slices from the *end* of the list in Python — returning the last
      `size` posts instead of the first.  Fix: either default page to 1
      (one-indexed) or use `skip = page * size` with a zero-indexed default.
"""
import logging
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from dependencies import get_analytics_service, get_author_store, get_current_author, get_post_service
from models import Author, AuthorCreate, PaginatedPosts, PostCreate, PostResponse, PostUpdate
from services.analytics_service import AnalyticsService
from services.post_service import PostService

logger = logging.getLogger(__name__)
router = APIRouter()


# ------------------------------------------------------------------ authors

@router.post("/authors", response_model=Author, status_code=201, tags=["authors"])
async def register_author(body: AuthorCreate):
    store = get_author_store()
    for a in store.values():
        if a.email == body.email:
            raise HTTPException(status_code=409, detail="Email already registered")
    author = Author(**body.dict())
    store[author.id] = author
    return author


@router.get("/authors/me", response_model=Author, tags=["authors"])
async def get_me(current_author: Annotated[Author, Depends(get_current_author)]):
    return current_author


# ------------------------------------------------------------------ posts

@router.post("", response_model=PostResponse, status_code=201)
async def create_post(
    body: PostCreate,
    current_author: Annotated[Author, Depends(get_current_author)],
    svc: Annotated[PostService, Depends(get_post_service)],
):
    post = await svc.create_post(body, author_id=current_author.id)
    return PostResponse(**post.dict())


@router.get("", response_model=PaginatedPosts)
async def list_posts(
    svc: Annotated[PostService, Depends(get_post_service)],
    tag: Optional[str] = None,
    author_id: Optional[str] = None,
    published_only: bool = True,
    page: int = Query(default=0, ge=0),   # zero-indexed page number
    size: int = Query(default=10, ge=1, le=100),
):
    # BUG #5: page=0 → skip = (0 - 1) * size = -size.
    # In Python, list[-n:] returns the last n elements, so the first page
    # silently returns the *most recently created* posts in reverse.
    # Page=1 accidentally works correctly (skip=0), page=2 skips one page, etc.
    skip = (page - 1) * size

    posts, total = await svc.list_posts(
        author_id=author_id,
        published_only=published_only,
        tag=tag,
        skip=skip,
        limit=size,
    )
    return PaginatedPosts(
        posts=[PostResponse(**p.dict()) for p in posts],
        total=total,
        page=page,
        size=size,
        has_next=(skip + size) < total,
    )


@router.get("/slug/{slug}", response_model=PostResponse)
async def get_by_slug(
    slug: str,
    svc: Annotated[PostService, Depends(get_post_service)],
    analytics: Annotated[AnalyticsService, Depends(get_analytics_service)],
):
    post = await svc.get_by_slug(slug)
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    await analytics.record_view(post.id)
    await svc.increment_views(post.id)
    return PostResponse(**post.dict())


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: str,
    svc: Annotated[PostService, Depends(get_post_service)],
    analytics: Annotated[AnalyticsService, Depends(get_analytics_service)],
):
    post = await svc.get_post(post_id)
    await analytics.record_view(post.id)
    await svc.increment_views(post.id)
    return PostResponse(**post.dict())


@router.put("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: str,
    body: PostUpdate,
    current_author: Annotated[Author, Depends(get_current_author)],
    svc: Annotated[PostService, Depends(get_post_service)],
):
    post = await svc.update_post(post_id, body, author_id=current_author.id)
    return PostResponse(**post.dict())


@router.delete("/{post_id}", status_code=204)
async def delete_post(
    post_id: str,
    current_author: Annotated[Author, Depends(get_current_author)],
    svc: Annotated[PostService, Depends(get_post_service)],
):
    await svc.delete_post(post_id, author_id=current_author.id)
