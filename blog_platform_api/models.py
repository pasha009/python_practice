"""
Pydantic models for the blog platform.

Bug to find:
  #4  PostCreate.normalize_slug validator calls v.lower() without guarding
      against None.  When a client omits the `slug` field, Pydantic passes
      None into the validator (always=True) and the method raises AttributeError.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, validator


class Author(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    bio: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Post(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    content: str
    slug: str
    author_id: str
    tags: List[str] = Field(default_factory=list)
    published: bool = False
    view_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    published_at: Optional[datetime] = None


class PostCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    content: str = Field(..., min_length=1)
    slug: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    published: bool = False

    @validator("slug", pre=True, always=True)
    def normalize_slug(cls, v: Optional[str], values: dict) -> str:
        if v is None:
            # Auto-generate from title when slug is omitted
            title: Optional[str] = values.get("title")
            # BUG #4: `title` is None when the `title` field itself failed
            # validation (Pydantic excludes failed fields from `values`).
            # More commonly triggered: slug is optional so callers routinely
            # omit it, but this branch calls title.lower() — if title happened
            # to be None for any reason, AttributeError is raised instead of a
            # clean validation error.
            # Fix: guard with `if title is None: return ""`
            return title.lower().replace(" ", "-").strip("-")
        return v.lower().replace(" ", "-").strip("-")


class PostUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    content: Optional[str] = None
    slug: Optional[str] = None
    tags: Optional[List[str]] = None
    published: Optional[bool] = None

    @validator("slug", pre=True)
    def normalize_slug(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return v.lower().replace(" ", "-").strip("-")


class PostResponse(BaseModel):
    id: str
    title: str
    content: str
    slug: str
    author_id: str
    tags: List[str]
    published: bool
    view_count: int
    created_at: datetime
    updated_at: datetime
    published_at: Optional[datetime]


class PaginatedPosts(BaseModel):
    posts: List[PostResponse]
    total: int
    page: int
    size: int
    has_next: bool


class AuthorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: str
    bio: Optional[str] = Field(None, max_length=500)
