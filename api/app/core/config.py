"""Configuração via variáveis de ambiente (sem defaults para segredos)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    kids_encryption_key: str  # 32 bytes em base64url
    jwt_secret: str
    app_env: str = "development"
    cookie_secure: bool = False
    cors_origins: str = "http://localhost:3000"
    frontend_url: str = "http://localhost:3000"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    reset_token_expire_minutes: int = 30
    retention_days: int = 30
    rate_limit_enabled: bool = True
    terms_version: str = "2026-12-v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
