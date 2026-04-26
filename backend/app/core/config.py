from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Application
    APP_NAME: str = "AeroApply"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database - SQLite for local demo, change to PostgreSQL for production
    DATABASE_URL: str = "sqlite:///C:/Users/Hamad/Gademly/backend/aeroapply.db"
    SUPABASE_URL: str | None = None
    SUPABASE_ANON_KEY: str | None = None
    SUPABASE_SERVICE_KEY: str | None = None

    # Redis (optional for demo)
    REDIS_URL: str = "redis://localhost:6379"
    UPSTASH_REDIS_REST_URL: str | None = None
    UPSTASH_REDIS_REST_TOKEN: str | None = None

    # JWT
    JWT_SECRET_KEY: str = "aeroapply-demo-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440 # 24 hours
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # MiniMax (optional for demo - will use dummy solver)
    MINIMAX_API_KEY: str | None = None
    MINIMAX_API_URL: str = "https://api.minimax.chat/v1"

    # Playwright
    PLAYWRIGHT_BROWSERS_PATH: str | None = None
    PLAYWRIGHT_HEADLESS: bool = True

    # Worker
    WORKER_CONCURRENCY: int = 30
    TASK_QUEUE_PREFIX: str = "aeroapply:tasks"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
