"""
Task CRUD endpoints.

Bug to find:
  #5  create_batch uses a lambda inside a for-loop.  The lambda closes over the
      loop variable `task` by *name*, not by value.  All background notifications
      will fire with the last task's id — the one `task` refers to after the loop.
"""
import logging
from typing import Annotated, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from dependencies import get_current_user, get_task_service
from models import BatchTaskCreate, Task, TaskCreate, TaskListResponse, TaskUpdate, User
from services.cache_service import cache
from services.task_service import TaskService

logger = logging.getLogger(__name__)
router = APIRouter()


# ------------------------------------------------------------------ helpers

async def _notify_task_created(task_id: str, user_id: str) -> None:
    logger.info("NOTIFY  task_created  task=%s  user=%s", task_id, user_id)


async def _get_owned_task(
    task_id: str,
    current_user: User,
    svc: TaskService,
) -> Task:
    task = await svc.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your task")
    return task


# ------------------------------------------------------------------ endpoints

@router.post("", response_model=Task, status_code=201)
async def create_task(
    body: TaskCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
):
    task = await svc.create(body, owner_id=current_user.id)
    await cache.delete(f"tasks:{current_user.id}")
    return task


@router.post("/batch", response_model=List[Task], status_code=201)
async def create_batch(
    body: BatchTaskCreate,
    background_tasks: BackgroundTasks,
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
):
    created = await svc.bulk_create(
        titles=body.titles,
        priority=body.priority,
        tags=body.tags,
        owner_id=current_user.id,
    )

    # BUG #5: `task` is a loop variable captured by reference in each lambda.
    # When the background tasks execute (after the response is sent), the loop
    # has already finished and `task` holds the last element of `created`.
    # Every notification will log the same task_id.
    # Fix: use a default argument — `lambda t=task: _notify_task_created(t.id, ...)`
    for task in created:
        background_tasks.add_task(
            lambda: _notify_task_created(task.id, current_user.id)
        )

    await cache.delete(f"tasks:{current_user.id}")
    return created


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
    status: Optional[str] = None,
    tag: Optional[str] = None,
):
    cache_key = f"tasks:{current_user.id}:{status}:{tag}"
    cached = await cache.get(cache_key)
    if cached is not None:
        return cached

    tasks = await svc.list_by_owner(current_user.id, status=status, tag=tag)
    response = TaskListResponse(tasks=tasks, total=len(tasks))
    await cache.set(cache_key, response, ttl=30)
    return response


@router.get("/by-priority", response_model=List[Task])
async def list_by_priority(
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
):
    return await svc.get_by_priority(current_user.id)


@router.get("/overdue", response_model=List[Task])
async def list_overdue(
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
):
    return await svc.get_overdue(current_user.id)


@router.get("/stats")
async def task_stats(
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
):
    return await svc.count_by_status(current_user.id)


@router.get("/{task_id}", response_model=Task)
async def get_task(
    task_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
):
    return await _get_owned_task(task_id, current_user, svc)


@router.put("/{task_id}", response_model=Task)
async def update_task(
    task_id: str,
    body: TaskUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
):
    await _get_owned_task(task_id, current_user, svc)
    updated = await svc.update(task_id, body, owner_id=current_user.id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Task not found")
    await cache.delete(f"tasks:{current_user.id}")
    return updated


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    svc: Annotated[TaskService, Depends(get_task_service)],
):
    deleted = await svc.delete(task_id, owner_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    await cache.delete(f"tasks:{current_user.id}")
