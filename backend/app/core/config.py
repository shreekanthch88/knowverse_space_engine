"""Environment-based application settings using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

EnvironmentType = Literal["development", "testing", "staging", "production"]
LogLevelType = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
LogFormatType = Literal["text", "json"]


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and optional `.env` file."""

    model_config = SettingsConfigDict(
        env_prefix="KNOWVERSE_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="KNOWVERSE SCIENCE ENGINE", min_length=1)
    brand: str = Field(default="KNOWVERSE", min_length=1)
    tagline: str = Field(default="EXPLORE BEYOND THE KNOWN.", min_length=1)
    app_version: str = Field(default="0.1.0", min_length=1)

    environment: EnvironmentType = Field(default="development")
    debug: bool = Field(default=False)

    host: str = Field(default="127.0.0.1", min_length=1)
    port: int = Field(default=8000, ge=1, le=65535)

    api_prefix: str = Field(default="/api/v1", min_length=1)
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://127.0.0.1:5173", "http://localhost:5173"]
    )

    log_level: LogLevelType = Field(default="INFO")
    log_format: LogFormatType = Field(default="text")

    projects_dir: Path = Field(default=Path("projects"))
    assets_dir: Path = Field(default=Path("assets"))
    templates_dir: Path = Field(default=Path("templates"))
    renders_dir: Path = Field(default=Path("renders"))
    exports_dir: Path = Field(default=Path("exports"))
    blender_executable: str | None = Field(default=None)
    blender_timeout_seconds: int = Field(default=300, ge=10, le=7200)
    ffmpeg_executable: str | None = Field(default=None)
    ffprobe_executable: str | None = Field(default=None)
    ffmpeg_timeout_seconds: int = Field(default=300, ge=10, le=7200)
    cloud_rendering_enabled: bool = Field(default=False)
    cloud_provider_name: str | None = Field(default=None)
    cloud_estimated_cost_usd: float = Field(default=0.0, ge=0.0)

    @field_validator("api_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        """Ensure API prefix starts with `/` and does not end with a trailing slash."""
        cleaned = value.strip()
        if not cleaned.startswith("/"):
            raise ValueError("api_prefix must start with '/'")
        if cleaned != "/" and cleaned.endswith("/"):
            cleaned = cleaned.rstrip("/")
        return cleaned

    @field_validator("projects_dir", "assets_dir", "templates_dir", "renders_dir", "exports_dir")
    @classmethod
    def validate_relative_storage_path(cls, value: Path) -> Path:
        """Reject empty or parent-traversal storage paths."""
        if not str(value).strip():
            raise ValueError("storage directory path must not be empty")
        if ".." in value.parts:
            raise ValueError("storage directory path must not contain parent traversal ('..')")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
