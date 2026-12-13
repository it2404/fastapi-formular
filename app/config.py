from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Konfigurace aplikace načítaná z prostředí / .env souboru."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "FastAPI Dotazník"
    database_url: str = "sqlite:///./data/dotaznik.db"
    admin_username: str = "admin"
    admin_password: str = "admin"
    seed_demo: bool = True
    log_level: str = "info"


@lru_cache
def get_settings() -> Settings:
    return Settings()
