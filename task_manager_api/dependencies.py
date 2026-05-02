from typing import Annotated

from fastapi import Depends, Header, HTTPException

from models import User, UserRole
from services.cache_service import cache
from services.task_service import TaskService

_user_store: dict[str, User] = {}
_task_service = TaskService()


def get_user_store() -> dict[str, User]:
    return _user_store


def get_task_service() -> TaskService:
    return _task_service


async def get_current_user(
    x_user_id: Annotated[str | None, Header()] = None,
) -> User:
    if x_user_id is None:
        raise HTTPException(status_code=401, detail="X-User-Id header required")
    user = get_user_store().get(x_user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


async def get_admin_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user
