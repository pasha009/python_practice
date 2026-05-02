from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from dependencies import get_admin_user, get_current_user, get_user_store
from models import User, UserCreate, UserRole

router = APIRouter()


@router.post("", response_model=User, status_code=201)
async def register_user(body: UserCreate):
    store = get_user_store()
    for user in store.values():
        if user.email == body.email:
            raise HTTPException(status_code=409, detail="Email already registered")
    user = User(username=body.username, email=body.email)
    store[user.id] = user
    return user


@router.post("/{user_id}/promote")
async def promote_to_admin(
    user_id: str,
    _admin: Annotated[User, Depends(get_admin_user)],
):
    store = get_user_store()
    user = store.get(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    store[user_id] = user.copy(update={"role": UserRole.ADMIN.value})
    return {"promoted": user_id}


@router.get("/me", response_model=User)
async def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


@router.get("/{user_id}", response_model=User)
async def get_user(
    user_id: str,
    _admin: Annotated[User, Depends(get_admin_user)],
):
    store = get_user_store()
    user = store.get(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user
