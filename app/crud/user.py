"""用户域的数据访问(与 DB 交互的原子操作)。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


async def get_users(db: AsyncSession) -> list[User]:
    """查询全部用户。"""
    result = await db.execute(select(User))
    return list(result.scalars().all())
