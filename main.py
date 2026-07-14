import asyncio
import os
import time
from datetime import datetime
from typing import Generic, Optional, TypeVar
from pydantic import BaseModel, Field

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Mapped, declarative_base, mapped_column

# 创建应用实例
app = FastAPI(title="我的第一个FastAPI应用", version="1.0.0")

# 路径参数与查询参数

# 定义路由
@app.get("/")
async def root():
    return {"message": "Hello Wrold"}

@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello, {name}!"}

# 统一响应格式
T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一API响应格式"""
    code: int = 200
    msg: str = "success"
    data: Optional[T] = None


# 路径参数：从URL路径中提取（统一响应示例）
@app.get("/users/{user_id}", response_model=ApiResponse)
async def get_user(user_id: int):
    if user_id <= 0:
        return ApiResponse(code=400, msg="用户ID必须大于0")
    # 模拟查询
    user = {"id": user_id, "name": f"User_{user_id}"}
    return ApiResponse(data=user)

# 查询参数：从URL问号后面提取
@app.get("/items")
async def list_items(
        skip: int = 0,
        limit: int = 10,
        category: str | None = None
):
    return {"skip": skip, "limit": limit, "category": category}

# 请求体与Pydantic模型

# 定义请求体模型
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=20, description="用户名")
    email: str = Field(..., description="邮箱地址")
    password: str = Field(..., min_length=8, description="密码")
    age: Optional[int] = Field(None, ge=0, le=150, description="年龄")
    tags: list[str] = []

# 定义响应体模型
class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    age: Optional[int]
    created_at: datetime

@app.post("/users", response_model=UserResponse)
async def create_user(user: UserCreate):
    return UserResponse(
        id=1,
        username=user.username,
        email=user.email,
        age=user.age,
        created_at=datetime.now()
    )

# 依赖注入：验证Token

# 定义一个依赖：验证Token
async def verify_token(authorization: str = Header(...)):
    """从请求头中提取并验证Token"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="无效的认证格式")
    token = authorization.replace("Bearer ", "")
    if token != "valid-token":
        raise HTTPException(status_code=401, detail="无效的Token")
    return {"user_id": 1, "username": "admin"}

# 使用依赖
@app.get("/protected")
async def protected_route(user: dict = Depends(verify_token)):
    return {"message": f"欢迎, {user['username']}!", "user": user}


# 同步 vs 异步：理解事件循环

# CPU密集型操作（供 mixed_endpoint 调用）
def sync_heavy_work():
    # CPU密集型操作
    return sum(range(1000000))

# 同步函数（适用于CPU密集型操作）
@app.get("/sync")
def sync_endpoint():
    # 同步操作，会阻塞线程
    return {"result": "done"}

# 异步函数（适用于I/O密集型操作）
@app.get("/async")
async def async_endpoint():
    # 模拟I/O操作：数据库查询、外部API调用等
    await asyncio.sleep(1)
    # 在等待期间，事件循环可以处理其他请求
    return {"result": "done after 1 second"}

# 混合使用：在异步函数中调用同步代码
@app.get("/mixed")
async def mixed_endpoint():
    # 使用 asyncio.to_thread 将同步代码放到线程池执行
    result = await asyncio.to_thread(sync_heavy_work)
    return {"result": result}


# 异步数据库：SQLAlchemy 2.0 + asyncpg

# 数据库配置
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:password@localhost/db")
engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

Base = declarative_base()


# 定义模型
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str]


# 依赖：获取数据库会话
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


@app.get("/users")
async def get_users(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User))
    users = result.scalars().all()
    return [{"id": u.id, "username": u.username, "email": u.email} for u in users]


# 全局异常处理：统一错误响应格式


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "msg": exc.detail, "data": None},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"code": 500, "msg": "服务器内部错误", "data": None},
    )


# 日志中间件：记录每个请求的耗时


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()

    # 记录请求信息
    print(f"收到请求: {request.method} {request.url.path}")

    # 继续处理请求
    response = await call_next(request)

    # 记录响应信息
    process_time = time.time() - start_time
    print(f"请求完成: {process_time:.4f}秒")

    # 在响应头中添加处理时间
    response.headers["X-Process-Time"] = str(process_time)
    return response

