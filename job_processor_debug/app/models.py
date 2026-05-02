from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, validator


class JobState(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobIn(BaseModel):
    name: str
    priority: int = Field(default=5, ge=0, le=10)
    deadline_seconds: int = Field(default=30, ge=1)
    payload: dict[str, Any] = Field(default_factory=dict)

    @validator("priority")
    def priority_within_deadline(cls, v: int, values: dict) -> int:
        # If deadline is short, priority must be high (>=7).
        if values["deadline_seconds"] < 5 and v < 7:
            raise ValueError("short deadline requires priority >= 7")
        return v

    @validator("deadline_seconds")
    def deadline_reasonable(cls, v: int) -> int:
        if v > 600:
            raise ValueError("deadline too long")
        return v


class JobOut(BaseModel):
    id: str
    name: str
    state: JobState
    priority: int
    progress: float = 0.0
    result: Any | None = None
    error: str | None = None
