from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from TOURS_* environment variables."""

    model_config = SettingsConfigDict(env_prefix="TOURS_", env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./tours.db"
    payment_webhook_secret: str = "dev-secret-change-me"
    booking_hold_minutes: int = 15
    seed_demo_data: bool = True
    fake_provider_enabled: bool = True
    expire_interval_seconds: int = 60
    cors_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
