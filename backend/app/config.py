import json
from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    allowed_owner_email: str | None = None
    allowed_owner_uid: str | None = None
    google_application_credentials: str | None = None
    firebase_service_account_json: str | None = None
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    telegram_webhook_secret: str | None = None
    telegram_bot_token: str | None = None
    allowed_telegram_user_id: int | None = None
    telegram_link_token_ttl_seconds: int = 600
    telegram_rate_limit_max_requests: int = 20
    telegram_rate_limit_window_seconds: int = 60

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed: object = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        raise ValueError("cors_origins must be a list of origin strings or comma-separated string")


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
