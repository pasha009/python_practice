from __future__ import annotations

import asyncio
import random

from app.core.retry import retry
from app.models import JobState
from app.services.jobs import Job, JobService


@retry(times=3, base_delay=0.05)
async def _do_step(job: Job, step: int) -> None:
    # Simulate flaky downstream
    if random.random() < 0.15:
        raise RuntimeError(f"transient failure step {step}")
    await asyncio.sleep(0.05)


async def run_job(svc: JobService, job: Job) -> None:
    svc.transition(job, JobState.RUNNING)
    try:
        steps = 5
        for i in range(steps):
            await _do_step(job, i)
            job.progress = (i + 1) / steps
            for q in list(job.subscribers):
                q.put_nowait(job.to_dict())
        job.result = {"ok": True}
        svc.transition(job, JobState.SUCCEEDED)
    except asyncio.CancelledError:
        svc.transition(job, JobState.CANCELLED)
        raise
    except Exception as e:
        job.error = str(e)
        svc.transition(job, JobState.FAILED)


async def schedule(svc: JobService, job: Job) -> None:
    job.task = asyncio.create_task(run_job(svc, job))
