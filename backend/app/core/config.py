from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Fatykhov Tech API"
    app_env: str = "development"
    debug: bool = False
    database_url: str = "postgresql+psycopg://fatykhov:fatykhov@localhost:5432/fatykhov_tech"
    cors_origins: str = "http://localhost:3000"

    media_root: str = "media"
    media_public_base_url: str = "http://localhost:8000"
    media_max_upload_bytes: int = Field(default=5 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024)

    auth_cookie_secure: bool = False
    auth_cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    telegram_bot_token: str = ""
    telegram_admin_username: str = ""
    telegram_admin_chat_id: str = ""
    telegram_api_base_url: str = "https://api.telegram.org"
    telegram_request_timeout_seconds: float = Field(default=10.0, gt=0, le=60)

    auth_code_length: int = Field(default=5, ge=5, le=5)
    auth_code_ttl_seconds: int = Field(default=30, ge=1, le=600)
    auth_max_attempts: int = Field(default=5, ge=1, le=20)
    auth_resend_cooldown_seconds: int = Field(default=30, ge=0, le=3600)
    auth_send_window_seconds: int = Field(default=600, ge=1)
    auth_max_sends_per_window: int = Field(default=10, ge=1)
    auth_session_ttl_seconds: int = Field(default=28800, ge=60)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def telegram_configured(self) -> bool:
        token = self.telegram_bot_token.strip()
        chat_id = self.telegram_admin_chat_id.strip()
        return (
            bool(token)
            and bool(chat_id)
            and not token.startswith("YOUR_")
            and not chat_id.startswith("YOUR_")
        )


settings = Settings()


def get_settings() -> Settings:
    return settings
