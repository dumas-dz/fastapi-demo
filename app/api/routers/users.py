"""用户域路由。"""

from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.crud.user import get_users as fetch_users
from app.schemas.common import ApiResponse
from app.schemas.user import UserCreate, UserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
async def list_users(db: AsyncSession = Depends(get_db)):
    users = await fetch_users(db)
    return [{"id": u.id, "username": u.username, "email": u.email} for u in users]


@router.post("", response_model=UserResponse)
async def create_user(user: UserCreate):
    return UserResponse(
        id=1,
        username=user.username,
        email=user.email,
        age=user.age,
        created_at=datetime.now(),
    )


@router.get("/{user_id}", response_model=ApiResponse)
async def get_user(user_id: int):
    if user_id <= 0:
        return ApiResponse(code=400, msg="用户ID必须大于0")
    user = {"id": user_id, "name": f"User_{user_id}"}
    return ApiResponse(data=user)
