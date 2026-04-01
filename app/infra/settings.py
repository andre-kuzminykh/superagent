"""Application settings loaded from environment."""
from __future__ import annotations

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Telegram
    telegram_bot_token: str = ""
    telegram_webhook_url: str = ""
    telegram_webhook_secret: str = ""

    # LLM
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_stt_model: str = "whisper-1"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/superagent"
    database_sync_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/superagent"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Google
    google_credentials_path: str = ""
    google_docs_folder_id: str = ""

    # Runtime
    max_repair_attempts: int = 3
    max_step_retries: int = 2
    run_timeout_seconds: int = 600
    max_actions_per_run: int = 50
    sandbox_timeout_seconds: int = 30

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    model_config = {"env_prefix": "", "env_file": ".env", "extra": "ignore"}


def get_settings() -> Settings:
    return Settings()
