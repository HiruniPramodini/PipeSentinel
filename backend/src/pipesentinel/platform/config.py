"""Application configuration for PipeSentinel."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

# Project configuration paths
PROJECT_ROOT = Path(__file__).resolve().parents[4]
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Define application configuration fields."""

    # Settings loading configuration
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        hide_input_in_errors=True,
    )

    # Environment configuration
    environment: Literal[
        "development",
        "testing",
        "production",
    ] = Field(
        default="development",
        validation_alias="PIPESENTINEL_ENV",
    )

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

    # Server configuration
    host: str = "127.0.0.1"

    port: int = Field(
        default=8100,
        ge=1,
        le=65535,
    )

    # Database configuration
    database_url: SecretStr

    # Connection pool configuration
    db_pool_size: int = Field(
        default=3,
        ge=1,
    )

    db_max_overflow: int = Field(
        default=2,
        ge=0,
    )

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr) -> SecretStr:
        """Validate the PostgreSQL database connection URL."""

        raw_url = value.get_secret_value()

        if not raw_url.strip():
            raise ValueError("Database URL cannot be empty")

        try:
            url = make_url(raw_url)
        except (ArgumentError, ValueError):
            raise ValueError("Invalid database URL") from None

        if url.drivername != "postgresql+psycopg":
            raise ValueError("Unsupported database driver")

        if not url.host:
            raise ValueError("Database hostname is required")

        if not url.username:
            raise ValueError("Database username is required")

        if not url.database:
            raise ValueError("Database name is required")

        if url.port is not None and not 1 <= url.port <= 65535:
            raise ValueError("Invalid database port")

        return value


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
