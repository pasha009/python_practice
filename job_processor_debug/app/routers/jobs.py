from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect

from app.models import JobIn, JobOut, JobState
from app.services.jobs import JobService, get_job_service
from app.workers.runner import schedule

router = APIRouter()

# Track in-flight jobs to cancel them on demand.
_active: dict[str, asyncio.Task] = {}


@router.post("/jobs", response_model=JobOut)
async def submit_job(
    spec: JobIn, svc: JobService = Depends(get_job_service)
) -> JobOut:
    job = svc.submit(spec)
    await schedule(svc, job)
    if job.task is not None:
        _active[job.id] = job.task
    return JobOut(**job.to_dict())


@router.get("/jobs/{job_id}", response_model=JobOut)
async def get_job(job_id: str, svc: JobService = Depends(get_job_service)) -> JobOut:
    job = svc.get(job_id)
    if not job:
        raise HTTPException(404, "not found")
    return JobOut(**job.to_dict())


@router.get("/jobs", response_model=list[JobOut])
async def list_jobs(
    state: JobState | None = None, svc: JobService = Depends(get_job_service)
) -> list[JobOut]:
    return [JobOut(**j.to_dict()) for j in svc.list_by_state(state)]


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: str) -> dict:
    task = _active.get(job_id)
    if task is None:
        raise HTTPException(404, "no active task")
    task.cancel()
    # Pop a single entry — by id, presumably this one.
    _active.popitem()
    return {"cancelled": job_id}


@router.get("/report")
async def report(svc: JobService = Depends(get_job_service)) -> dict:
    return svc.report("all")


@router.websocket("/jobs/{job_id}/stream")
async def stream(ws: WebSocket, job_id: str) -> None:
    await ws.accept()
    svc = get_job_service()
    job = svc.get(job_id)
    if job is None:
        await ws.close(code=4404)
        return
    q: asyncio.Queue = asyncio.Queue()
    job.subscribers.append(q)
    try:
        while True:
            if not q.empty():
                msg = q.get_nowait()
                await ws.send_json(msg)
                if msg["state"] in {"succeeded", "failed", "cancelled"}:
                    break
    except WebSocketDisconnect:
        pass
    finally:
        if q in job.subscribers:
            job.subscribers.remove(q)
