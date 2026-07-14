"""应用入口:创建 app、lifespan 建表、挂载中间件 / 异常处理 / 路由。"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routers import system, users
from app.core.config import settings
from app.core.database import Base, engine
from app.exception_handlers import register_exception_handlers
from app.middleware.logging import ProcessTimeMiddleware
from app.models import User  # noqa: F401  确保模型注册到 Base.metadata

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 开发期:启动时自动建表。生产环境请改用 Alembic 迁移。
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表已就绪")
    yield
    await engine.dispose()


app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=lifespan)

# 横切关注点
app.add_middleware(ProcessTimeMiddleware)
register_exception_handlers(app)


# 健康检查(根路径,便于容器/K8s 探针)
@app.get("/", tags=["health"])
async def root():
    return {"status": "ok"}


# 业务路由(统一 /api/v1 前缀)
app.include_router(system.router, prefix=settings.API_V1_PREFIX)
app.include_router(users.router, prefix=settings.API_V1_PREFIX)
