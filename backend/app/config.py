from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "RewardFlow"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://rewardflow:rewardflow@localhost:5432/rewardflow"
    jwt_secret: str = Field(default="development-only-change-me-32-chars", min_length=32)
    webhook_secret: str = Field(default="development-webhook-secret-change-me", min_length=24)
    access_token_minutes: int = 30
    webhook_max_age_seconds: int = 300
    webhook_max_bytes: int = 32_768
    webhook_rate_limit_per_minute: int = 120
    cookie_secure: bool = False
    cors_origins: str = "http://localhost,http://localhost:5173"
    max_job_attempts: int = 5
    worker_lock_timeout_seconds: int = 120

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
