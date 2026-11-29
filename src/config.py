"""Configuration management using Pydantic Settings."""

from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    telegram_bot_token: str = Field(
        ...,
        alias="TELEGRAM_BOT_TOKEN",
        description="Telegram bot token obtained from BotFather"
    )
    telegram_admin_chat_id: int = Field(
        ...,
        alias="TELEGRAM_ADMIN_CHAT_ID",
        description="Authorized Telegram Chat ID for administrative actions"
    )

    gemini_api_key: str = Field(
        default="",
        alias="GEMINI_API_KEY",
        description="Google Gemini API key for response drafting"
    )
    gemini_model: str = Field(
        default="gemini-2.5-flash",
        alias="GEMINI_MODEL",
        description="Gemini model identifier"
    )

    google_business_account_id: str = Field(
        default="",
        alias="GOOGLE_BUSINESS_ACCOUNT_ID",
        description="Google Business account resource ID"
    )
    google_business_location_id: str = Field(
        default="",
        alias="GOOGLE_BUSINESS_LOCATION_ID",
        description="Google Business location resource ID"
    )
    google_oauth_token_file: str = Field(
        default="token.json",
        alias="GOOGLE_OAUTH_TOKEN_FILE",
        description="Path to stored Google OAuth token credentials"
    )
    google_oauth_client_secrets_file: str = Field(
        default="client_secrets.json",
        alias="GOOGLE_OAUTH_CLIENT_SECRETS_FILE",
        description="Path to Google Cloud client secrets credentials"
    )
    google_oauth_token_json: str = Field(
        default="",
        alias="GOOGLE_OAUTH_TOKEN_JSON",
        description="Raw JSON string of OAuth token for containerized deployments"
    )
    google_oauth_client_secrets_json: str = Field(
        default="",
        alias="GOOGLE_OAUTH_CLIENT_SECRETS_JSON",
        description="Raw JSON string of client secrets for containerized deployments"
    )

    port: int = Field(
        default=8080,
        alias="PORT",
        description="HTTP port for container health checks"
    )

    log_level: str = Field(
        default="INFO",
        alias="LOG_LEVEL",
        description="Logging level threshold"
    )

    polling_interval_minutes: int = Field(
        default=180,
        alias="POLLING_INTERVAL_MINUTES",
        description="Interval in minutes between automatic review scans"
    )
    auto_notify_enabled: bool = Field(
        default=True,
        alias="AUTO_NOTIFY_ENABLED",
        description="Enable automatic background review notifications"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Retrieve cached application settings instance."""
    return Settings()
