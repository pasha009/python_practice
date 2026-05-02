from __future__ import annotations

import asyncio
import secrets
from collections import defaultdict
from typing import Any

from app.core.cache import cached_method
from app.models import JobIn, JobState


class Job:
    def __init__(self, spec: JobIn) -> None:
        self.id = secrets.token_hex(6)
        self.spec = spec
        self.state: JobState = JobState.PENDING
        self.progress: float = 0.0
        self.result: Any | None = None
        self.error: str | None = None
        self.task: asyncio.Task | None = None
        self.subscribers: list[asyncio.Queue] = []

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.spec.name,
            "state": self.state.value,
            "priority": self.spec.priority,
            "progress": self.progress,
            "result": self.result,
            "error": self.error,
        }


class JobService:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._by_state: dict[JobState, set[str]] = defaultdict(set)

    def submit(self, spec: JobIn) -> Job:
        job = Job(spec)
        self._jobs[job.id] = job
        self._by_state[JobState.PENDING].add(job.id)
        return job

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def list_by_state(self, state: JobState | None) -> list[Job]:
        if state is None:
            return list(self._jobs.values())
        return [self._jobs[i] for i in self._by_state[state]]

    def transition(self, job: Job, new: JobState) -> None:
        self._by_state[job.state].discard(job.id)
        job.state = new
        self._by_state[new].add(job.id)
        for q in list(job.subscribers):
            q.put_nowait(job.to_dict())

    @cached_method(maxsize=8)
    def report(self, bucket: str = "all") -> dict:
        """Expensive aggregation. Cached because it iterates everything."""
        counts = {s.value: 0 for s in JobState}
        for j in self._jobs.values():
            counts[j.state.value] += 1
        return {"bucket": bucket, "counts": counts, "total": len(self._jobs)}


def get_job_service() -> JobService:
    """FastAPI dependency. Creates a fresh service per call."""
    return JobService()
