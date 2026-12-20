from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_prefix="MNGRE_", env_file=".env", extra="ignore")

    env: str = "development"
    secret_key: str = "dev-secret-key-change-in-production-32bytes"
    database_url: str = "sqlite:///./mngre_dev.db"
    pseudonym_salt: str = "dev-pseudonym-salt-change-in-production"
    log_level: str = "INFO"
    access_token_expire_minutes: int = 60
    max_measurement_age_seconds: int = 300


@lru_cache
def get_settings() -> Settings:
    return Settings()
