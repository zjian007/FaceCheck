"""Application configuration loaded from environment / .env file."""
from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized config. Reads from process env, falling back to ../.env."""

    model_config = SettingsConfigDict(
        # Look for .env in the repo root (one level up from backend/)
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Anthropic ---
    anthropic_api_key: str = Field(default="", description="Anthropic API key")
    claude_model: str = Field(default="claude-sonnet-4-6")
    claude_max_tokens: int = Field(default=1024)

    # --- Server ---
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8000)
    cors_origins: str = Field(default="http://localhost:5173,http://localhost:3000")

    # --- Storage ---
    # Local default: file-based SQLite.
    db_path: str = Field(default="./data/facecheck.db")
    # Production: Railway / any Postgres provider injects this. When set
    # (and matching a postgres:// or postgresql:// scheme), the DB layer
    # uses Postgres instead of SQLite. Empty string = SQLite mode.
    database_url: str = Field(
        default="",
        description="Postgres DSN. If set, overrides SQLite. Railway injects this automatically.",
    )

    # --- Agentic thresholds ---
    alert_score_threshold: float = Field(default=7.0)
    trend_days: int = Field(default=3)
    rolling_window_days: int = Field(default=7)

    # --- Logging ---
    log_level: str = Field(default="INFO")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
