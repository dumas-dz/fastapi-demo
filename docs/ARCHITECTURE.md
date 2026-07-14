# 架构文档:从单文件 demo 到企业级 FastAPI 项目

> 本文档描述如何把根目录的单文件 demo(`main.py`,保留不动)演进为分层的企业级项目结构(位于 `app/` 包)。两者并存、互不影响。

## 1. 目标与原则

- **职责分离**:配置、模型、Schema、数据访问、业务、路由、中间件、异常各自独立。
- **地道 FastAPI 命名**:不刻意对齐 Spring Boot。数据访问层用 `crud/`(而非 `repositories/`),路由用 `api/routers/`。
- **可测试、可扩展**:新增业务域只需加一套 `models/schemas/crud/router`,不动其它部分。
- **向后兼容的 demo**:根目录 `main.py` 作为教学样例保留,行为不变。

## 2. 目录结构

```
fastapi-demo/
├── main.py                         # 【保留】单文件 demo(教学样例)
├── README.md                       # 【保留】demo 的说明文档
├── docs/
│   └── ARCHITECTURE.md             # 本文档
├── .env                            # 本地配置(优先级低于环境变量)
├── app/                            # 企业级项目包
│   ├── __init__.py
│   ├── main.py                     # 入口:创建 app、lifespan、挂路由/中间件/异常
│   ├── core/
│   │   ├── config.py               # Settings(pydantic-settings,读 .env)
│   │   ├── database.py             # engine / AsyncSessionLocal / Base / get_db
│   │   └── security.py             # verify_token 等鉴权依赖
│   ├── models/
│   │   └── user.py                 # SQLAlchemy ORM:User
│   ├── schemas/
│   │   ├── common.py               # 统一响应 ApiResponse[T]
│   │   └── user.py                 # UserCreate / UserResponse(Pydantic)
│   ├── crud/
│   │   └── user.py                 # 数据访问:get_users 等
│   ├── api/
│   │   ├── deps.py                 # 公共依赖聚合(get_db、verify_token)
│   │   └── routers/
│   │       ├── system.py           # 基础/演示路由(hello、items、sync/async/mixed、protected)
│   │       └── users.py            # 用户域路由
│   ├── middleware/
│   │   └── logging.py              # 纯 ASGI 计时日志中间件(X-Process-Time)
│   └── exception_handlers.py       # 统一异常处理(HTTPException + 兜底 Exception)
└── venv/
```

## 3. 分层职责

| 层 | 模块 | 职责 | 依赖方向 |
|---|---|---|---|
| 入口 | `app.main` | 组装:创建 app、lifespan 建表、挂路由/中间件/异常 | 指向所有层 |
| 配置 | `core.config` | 集中管理环境相关参数 | 无 |
| 基础设施 | `core.database` | 引擎、会话工厂、`Base`、`get_db` | core.config |
| 鉴权 | `core.security` | Token 校验依赖 | 无 |
| 模型 | `models.*` | ORM 实体(对应表结构) | core.database |
| Schema | `schemas.*` | 请求/响应 DTO(校验与序列化) | 无 |
| 数据访问 | `crud.*` | 与 DB 交互的原子操作 | models、core.database |
| 路由 | `api.routers.*` | HTTP 适配,调用 crud/service | schemas、crud、api.deps |
| 中间件 | `middleware.*` | 横切:日志/计时等 | 无 |
| 异常 | `exception_handlers` | 统一错误体 | 无 |

> 依赖方向严格自上而下,避免循环依赖。`models` 不 import `schemas`,`crud` 不 import `routers`。

## 4. 关键设计决策

### 4.1 命名:地道 FastAPI 而非 Spring
- `crud/` 而非 `repositories/`(FastAPI 官方文档与模板惯例)。
- `api/routers/` 而非 `controllers/`。
- Repository/Service 层**按需引入**:本项目当前业务简单,路由直接调 `crud`;若业务逻辑变复杂,再新增 `services/` 层承接。

### 4.2 配置管理
- `core/config.py` 用 `pydantic-settings` 的 `BaseSettings`,从 `.env` 与环境变量读取。
- 读取优先级:**环境变量 > .env 文件 > 代码默认值**。
- 默认 `DATABASE_URL` 指向本地 PG。

### 4.3 API 版本化
- 业务路由统一挂到 `/api/v1` 前缀(`settings.API_V1_PREFIX`,可配置)。
- 健康检查 `GET /` 保留在根路径(便于容器/K8s 探针)。
- 示例:`GET /api/v1/users`、`GET /api/v1/users/{user_id}`、`POST /api/v1/users`。

### 4.4 数据库与迁移
- 开发期:`lifespan` 启动时执行 `Base.metadata.create_all`,自动建表,开箱即用。
- 生产期:**应替换为 Alembic** 做版本化迁移(对应 Spring 的 Flyway/Liquibase)。这是首要的后续演进项。

### 4.5 中间件:纯 ASGI 而非 BaseHTTPMiddleware
- 计时日志中间件用**纯 ASGI**实现,而非 `@app.middleware("http")`(底层 `BaseHTTPMiddleware`)。
- 原因:`BaseHTTPMiddleware` 在 Starlette 中存在已知问题(可能干扰异常处理、有额外开销);纯 ASGI 中间件更轻、更稳,是企业级推荐写法。

### 4.6 统一响应与异常
- 成功响应:`schemas.common.ApiResponse[T]`(`code/msg/data`)。
- 错误响应:全局异常处理器把 `HTTPException` 与兜底 `Exception` 都转成同结构的 JSON,保证响应体一致。

## 5. 请求流转

```
HTTP 请求
  └─ ProcessTimeMiddleware(纯 ASGI:计时 + 写 X-Process-Time 响应头)
       └─ ExceptionMiddleware(持有 app.exception_handlers)
            └─ Router
                 └─ 路由函数
                      ├─ Depends(get_db) → AsyncSession
                      ├─ Depends(verify_token) → 当前用户
                      └─ 调用 crud.* → 操作 ORM → DB
```

异常在路由层抛出后,由 `ExceptionMiddleware` 捕获并交给注册的处理器,转成统一错误体;中间件只负责计时与响应头,不吞异常。

## 6. 旧 main.py → 新模块映射

| 旧位置(main.py) | 新位置 |
|---|---|
| `DATABASE_URL` / `engine` / `AsyncSessionLocal` / `Base` / `get_db` | `core/config.py` + `core/database.py` |
| `ApiResponse` | `schemas/common.py` |
| `UserCreate` / `UserResponse` | `schemas/user.py` |
| `User`(ORM) | `models/user.py` |
| `verify_token` | `core/security.py` |
| `log_requests` 中间件 | `middleware/logging.py` |
| 两个 exception handler | `exception_handlers.py` |
| `select(User)` 查询 | `crud/user.py` |
| `@app.get/post` 路由 | `api/routers/users.py`、`api/routers/system.py` |
| `app = FastAPI(...)` + 组装 | `app/main.py` |

## 7. 运行

```bash
# demo(根目录单文件,保留)
uvicorn main:app --reload

# 企业级项目(app 包)
uvicorn app.main:app --reload
```

- Swagger UI:`http://127.0.0.1:8000/docs`
- 配置:编辑 `.env`,或用环境变量覆盖,例如
  `DATABASE_URL="postgresql+asyncpg://Dumas@localhost/fastapi_demo"`

## 8. 测试策略

- 冒烟测试:启动 `app.main:app`,在本地 PG(`fastapi_demo`)上验证全部端点(见任务 #10)。
- 后续:在 `tests/` 下用 `pytest` + `httpx.AsyncClient` 补齐单元/集成测试,目标覆盖率 ≥ 80%。

## 9. 后续演进(按优先级)

1. **Alembic 迁移**:替换 `create_all`,支持表结构版本化演进。
2. **真鉴权**:把硬编码 `valid-token` 换成 JWT/OAuth2(`python-jose`/`PyJWT`)。
3. **services 层**:业务变复杂时引入,承接跨 crud 的编排逻辑。
4. **可观测性**:结构化日志(`logging`/`structlog`)、metrics、tracing。
5. **测试**:pytest 镜像结构 + CI 门禁、ruff、mypy。
6. **部署**:Dockerfile + 健康检查、CI/CD。
