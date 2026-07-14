"""基础/演示路由。"""

import asyncio

from fastapi import APIRouter, Depends

from app.api.deps import verify_token

router = APIRouter(tags=["system"])


@router.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello, {name}!"}


@router.get("/items")
async def list_items(skip: int = 0, limit: int = 10, category: str | None = None):
    return {"skip": skip, "limit": limit, "category": category}


@router.get("/protected")
async def protected_route(user: dict = Depends(verify_token)):
    return {"message": f"欢迎, {user['username']}!", "user": user}


def _sync_heavy_work() -> int:
    """CPU 密集型操作示例。"""
    return sum(range(1000000))


@router.get("/sync")
def sync_endpoint():
    # 同步操作,会阻塞线程
    return {"result": "done"}


@router.get("/async")
async def async_endpoint():
    # 模拟 I/O 操作:数据库查询、外部 API 调用等
    await asyncio.sleep(1)
    return {"result": "done after 1 second"}


@router.get("/mixed")
async def mixed_endpoint():
    # 把同步阻塞代码放到线程池执行,避免阻塞事件循环
    result = await asyncio.to_thread(_sync_heavy_work)
    return {"result": result}
