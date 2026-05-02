"""
In-memory task store with full CRUD and priority-sorted queries.

Bug to find:
  #4  get_by_priority sorts on the raw string value of TaskPriority.
      Alphabetical order is "high" < "low" < "medium", so reverse=True yields
      [medium, low, high] — the exact opposite of what callers expect.
"""
import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from models import Task, TaskCreate, TaskPriority, TaskStatus, TaskUpdate

logger = logging.getLogger(__name__)

_PRIORITY_ORDER = {
    TaskPriority.HIGH.value: 2,
    TaskPriority.MEDIUM.value: 1,
    TaskPriority.LOW.value: 0,
}


class TaskService:
    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------ create

    async def create(self, data: TaskCreate, owner_id: str) -> Task:
        task = Task(**data.dict(), owner_id=owner_id)
        async with self._lock:
            self._tasks[task.id] = task
        logger.info("Created task %s for owner %s", task.id, owner_id)
        return task

    async def bulk_create(
        self,
        titles: List[str],
        priority: TaskPriority,
        tags: List[str],
        owner_id: str,
    ) -> List[Task]:
        created: List[Task] = []
        for title in titles:
            data = TaskCreate(title=title, priority=priority, tags=list(tags))
            created.append(await self.create(data, owner_id))
        return created

    # -------------------------------------------------------------------- read

    async def get(self, task_id: str) -> Optional[Task]:
        return self._tasks.get(task_id)

    async def list_by_owner(
        self,
        owner_id: str,
        status: Optional[str] = None,
        tag: Optional[str] = None,
    ) -> List[Task]:
        tasks = [t for t in self._tasks.values() if t.owner_id == owner_id]
        if status:
            tasks = [t for t in tasks if t.status == status]
        if tag:
            tasks = [t for t in tasks if tag in t.tags]
        return tasks

    async def get_by_priority(self, owner_id: str) -> List[Task]:
        """Return all tasks for *owner_id* sorted highest-priority first."""
        tasks = await self.list_by_owner(owner_id)
        # BUG #4: sorting by `t.priority` compares the raw string values
        # ("high", "low", "medium").  reverse=True gives alphabetical descending:
        # medium → low → high.  Fix: use _PRIORITY_ORDER[t.priority] as sort key.
        return sorted(tasks, key=lambda t: t.priority, reverse=True)

    async def get_overdue(self, owner_id: str) -> List[Task]:
        tasks = await self.list_by_owner(owner_id)
        return [t for t in tasks if t.is_overdue()]

    # ------------------------------------------------------------------ update

    async def update(
        self, task_id: str, data: TaskUpdate, owner_id: str
    ) -> Optional[Task]:
        async with self._lock:
            task = self._tasks.get(task_id)
            if task is None or task.owner_id != owner_id:
                return None
            updated = task.dict()
            updated.update(data.dict(exclude_unset=True))
            if data.status == TaskStatus.COMPLETED.value:
                updated["completed_at"] = datetime.utcnow()
            self._tasks[task_id] = Task(**updated)
            return self._tasks[task_id]

    # ------------------------------------------------------------------ delete

    async def delete(self, task_id: str, owner_id: str) -> bool:
        async with self._lock:
            task = self._tasks.get(task_id)
            if task is None or task.owner_id != owner_id:
                return False
            del self._tasks[task_id]
            return True

    # ------------------------------------------------------------------- stats

    async def count_by_status(self, owner_id: str) -> dict[str, int]:
        tasks = await self.list_by_owner(owner_id)
        counts: dict[str, int] = {s.value: 0 for s in TaskStatus}
        for task in tasks:
            counts[task.status] = counts.get(task.status, 0) + 1
        return counts
