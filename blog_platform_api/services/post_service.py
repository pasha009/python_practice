"""
In-memory post store.

Bug to find:
  #3  update_post calls self._save(updated_post) without await.
      _save is an async method that acquires a lock and writes to the dict.
      Without await, Python creates the coroutine object but never schedules
      it — the store is never updated.  The endpoint returns 200 with the
      new data, but the next GET returns the old version.  Python also emits
      a RuntimeWarning about the unawaited coroutine (easy to miss in logs).
"""
import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from fastapi import HTTPException

from models import Post, PostCreate, PostUpdate
from services.cache_service import lru_cache

logger = logging.getLogger(__name__)


class PostService:
    def __init__(self) -> None:
        self._db: dict[str, Post] = {}
        self._db_lock = asyncio.Lock()

    # ------------------------------------------------------------------ internal

    async def _save(self, post: Post) -> None:
        async with self._db_lock:
            self._db[post.id] = post
            logger.debug("Saved post %s", post.id)

    async def _get_or_404(self, post_id: str) -> Post:
        post = self._db.get(post_id)
        if post is None:
            raise HTTPException(status_code=404, detail="Post not found")
        return post

    # ------------------------------------------------------------------ create

    async def create_post(self, data: PostCreate, author_id: str) -> Post:
        await self._check_slug_unique(data.slug)
        post = Post(
            **data.dict(),
            author_id=author_id,
            published_at=datetime.utcnow() if data.published else None,
        )
        await self._save(post)
        await lru_cache.delete(f"posts:{author_id}")
        return post

    # -------------------------------------------------------------------- read

    async def get_post(self, post_id: str) -> Post:
        cached = await lru_cache.get(f"post:{post_id}")
        if cached is not None:
            return cached
        post = await self._get_or_404(post_id)
        await lru_cache.set(f"post:{post_id}", post)
        return post

    async def get_by_slug(self, slug: str) -> Optional[Post]:
        return next((p for p in self._db.values() if p.slug == slug), None)

    async def list_posts(
        self,
        author_id: Optional[str] = None,
        published_only: bool = False,
        tag: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[List[Post], int]:
        posts = list(self._db.values())
        if author_id:
            posts = [p for p in posts if p.author_id == author_id]
        if published_only:
            posts = [p for p in posts if p.published]
        if tag:
            posts = [p for p in posts if tag in p.tags]
        posts.sort(key=lambda p: p.created_at, reverse=True)
        return posts[skip : skip + limit], len(posts)

    # ------------------------------------------------------------------ update

    async def update_post(
        self, post_id: str, data: PostUpdate, author_id: str
    ) -> Post:
        post = await self._get_or_404(post_id)
        if post.author_id != author_id:
            raise HTTPException(status_code=403, detail="Not your post")

        if data.slug is not None and data.slug != post.slug:
            await self._check_slug_unique(data.slug)

        updated_fields = data.dict(exclude_unset=True)
        if "published" in updated_fields and updated_fields["published"] and not post.published:
            updated_fields["published_at"] = datetime.utcnow()

        updated_post = post.copy(update={**updated_fields, "updated_at": datetime.utcnow()})

        # BUG #3: missing `await`.  The coroutine is created and immediately
        # garbage-collected without executing.  The in-memory store is never
        # updated, but the caller receives the new data and thinks it succeeded.
        self._save(updated_post)

        await lru_cache.delete(f"post:{post_id}")
        return updated_post

    # ------------------------------------------------------------------ delete

    async def delete_post(self, post_id: str, author_id: str) -> None:
        post = await self._get_or_404(post_id)
        if post.author_id != author_id:
            raise HTTPException(status_code=403, detail="Not your post")
        async with self._db_lock:
            del self._db[post_id]
        await lru_cache.delete(f"post:{post_id}")

    # ------------------------------------------------------------------ helpers

    async def _check_slug_unique(self, slug: str) -> None:
        existing = await self.get_by_slug(slug)
        if existing is not None:
            raise HTTPException(status_code=409, detail=f"Slug '{slug}' already in use")

    async def increment_views(self, post_id: str) -> int:
        async with self._db_lock:
            post = self._db.get(post_id)
            if post is None:
                return 0
            updated = post.copy(update={"view_count": post.view_count + 1})
            self._db[post_id] = updated
        await lru_cache.delete(f"post:{post_id}")
        return updated.view_count
