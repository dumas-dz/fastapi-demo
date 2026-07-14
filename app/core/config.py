"""集中式配置:从环境变量与 .env 读取。

优先级:真实环境变量 > .env 文件 > 下方默认值。
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # 应用
    APP_NAME: str = "FastAPI Demo"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    # 数据库
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost/db"
    DB_ECHO: bool = False


settings = Settings()
