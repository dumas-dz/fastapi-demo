# FastAPI Demo

一个用于学习 FastAPI 的示例服务,演示了路由、请求体校验、依赖注入、统一响应、全局异常处理、中间件以及异步数据库访问(SQLAlchemy 2.0 + asyncpg)。

> 当前为**单文件教学版**(`main.py`),所有逻辑集中在一个文件里以便循序阅读。后续可按企业级分层拆分(见文末「后续演进」)。

## 功能一览

| 分类 | 端点 | 说明 |
|------|------|------|
| 基础 | `GET /` | 健康检查 |
| 路径参数 | `GET /hello/{name}` | 从 URL 路径取参 |
| 统一响应 | `GET /users/{user_id}` | 返回 `ApiResponse(code/msg/data)`;`id<=0` 返回 `code=400` |
| 查询参数 | `GET /items?skip=0&limit=10&category=` | 从 query string 取参 |
| 请求体 | `POST /users` | Pydantic 校验(`UserCreate` → `UserResponse`) |
| 依赖注入 | `GET /protected` | 需 `Authorization: Bearer valid-token` |
| 同步/异步 | `GET /sync` · `GET /async` · `GET /mixed` | 对比同步、异步、`asyncio.to_thread` 三种写法 |
| 数据库 | `GET /users` | 异步查询 `users` 表 |

横切能力:
- **统一响应格式** `ApiResponse[T]`(泛型,`code/msg/data`)
- **全局异常处理**:`HTTPException` 与兜底 `Exception` 都转换为统一错误体
- **日志中间件**:记录每个请求耗时,并在响应头写入 `X-Process-Time`
- **异步数据库**:SQLAlchemy 2.0 `AsyncSession` + asyncpg

## 环境要求

- Python ≥ 3.11
- PostgreSQL(本机已安装可直接用,或用 Docker)

## 安装

```bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi "uvicorn[standard]" sqlalchemy asyncpg
# 可选:用于单测/内存数据库验证
pip install httpx aiosqlite
```

## 数据库配置

`DATABASE_URL` 通过环境变量读取,默认值:

```
postgresql+asyncpg://user:password@localhost/db
```

### 方式 A:使用本机已有的 PostgreSQL(推荐,无需 Docker)

本机 Homebrew 安装的 PostgreSQL 默认走 `trust` 本地认证。创建一个干净的 dev 库并复用现有角色:

```bash
psql postgres -c 'CREATE DATABASE fastapi_demo OWNER "你的用户名"'
export DATABASE_URL="postgresql+asyncpg://$USER@localhost/fastapi_demo"
```

> 注意:PostgreSQL 对未加引号的标识符会折叠为小写。若用户名含大写字母(如 `Dumas`),`OWNER` 后必须加双引号:`OWNER "Dumas"`。

首次运行前需要建表 + 写入示例数据(用一段一次性脚本):

```bash
python - <<'PY'
import asyncio
from sqlalchemy import delete
import main

async def setup():
    async with main.engine.begin() as conn:
        await conn.run_sync(main.Base.metadata.create_all)
    async with main.AsyncSessionLocal() as s:
        await s.execute(delete(main.User))
        s.add_all([main.User(username="alice", email="alice@example.com"),
                   main.User(username="bob", email="bob@example.com")])
        await s.commit()
    await main.engine.dispose()

asyncio.run(setup())
print("seeded")
PY
```

### 方式 B:用 Docker 启动一个独立的 PostgreSQL

若本机 5432 已被占用,映射到其它端口(例如 5433):

```bash
docker run -d --name fastapi-pg \
  -e POSTGRES_USER=user -e POSTGRES_PASSWORD=password -e POSTGRES_DB=db \
  -p 5433:5432 postgres:16

export DATABASE_URL="postgresql+asyncpg://user:password@localhost:5433/db"
```

## 运行

```bash
uvicorn main:app --reload
```

打开交互式文档:
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API 示例

```bash
# 统一响应
curl http://127.0.0.1:8000/users/1
# {"code":200,"msg":"success","data":{"id":1,"name":"User_1"}}

# 参数错误走统一错误体
curl http://127.0.0.1:8000/users/0
# {"code":400,"msg":"用户ID必须大于0","data":null}

# 数据库查询
curl http://127.0.0.1:8000/users

# 受保护接口(依赖注入)
curl -H "Authorization: Bearer valid-token" http://127.0.0.1:8000/protected

# 观察日志中间件写入的耗时响应头
curl -i http://127.0.0.1:8000/sync | grep -i X-Process-Time
```

## 当前项目结构

```
fastapi-demo/
├── main.py          # 全部代码(路由、模型、依赖、异常处理、中间件)
├── venv/            # 虚拟环境
└── README.md
```

## 验证情况

下列能力已在本机 PostgreSQL 上端到端验证通过:

- `GET /users`:真实异步查询,返回 `alice`/`bob`
- 统一响应 `ApiResponse` 正常(成功与 `code=400` 两种路径)
- `HTTPException` 处理器:无效 token 返回 `{"code":401,...}`
- 兜底 `Exception` 处理器:抛出异常时返回 `{"code":500,"msg":"服务器内部错误","data":null}`
- 日志中间件:响应头包含 `X-Process-Time`

> 提示:在测试中调用会抛 500 的端点时,`TestClient` 默认会把异常重新抛出;如需查看统一错误体,请用 `TestClient(app, raise_server_exceptions=False)`。

## 后续演进

当前是教学用单文件,生产/团队项目建议拆分为分层架构(配置 / 模型 / Schema / 仓储 / 服务 / 路由 / 中间件 / 异常),并引入 Alembic 做数据库迁移。具体拆分方案可对照 Spring Boot 分层来设计(另见架构方案文档)。
