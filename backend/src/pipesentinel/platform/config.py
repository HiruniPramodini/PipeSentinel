"""Application configuration for PipeSentinel."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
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
        populate_by_name=True,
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

    # Human OIDC access-token verification. Both issuer and audience must be set
    # together; omitting both keeps authentication unavailable until configured.
    oidc_issuer: str | None = Field(
        default=None, validation_alias="PIPESENTINEL_OIDC_ISSUER"
    )
    oidc_audience: str | None = Field(
        default=None, validation_alias="PIPESENTINEL_OIDC_AUDIENCE"
    )
    oidc_jwks_cache_seconds: int = Field(
        default=300,
        ge=5,
        le=86400,
        validation_alias="PIPESENTINEL_OIDC_JWKS_CACHE_SECONDS",
    )
    oidc_http_timeout_seconds: int = Field(
        default=3,
        ge=1,
        le=30,
        validation_alias="PIPESENTINEL_OIDC_HTTP_TIMEOUT_SECONDS",
    )
    oidc_jwks_refresh_cooldown_seconds: int = Field(
        default=5,
        ge=0,
        le=300,
        validation_alias="PIPESENTINEL_OIDC_JWKS_REFRESH_COOLDOWN_SECONDS",
    )

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = Field(
        default="INFO",
        validation_alias=AliasChoices("PIPESENTINEL_LOG_LEVEL", "LOG_LEVEL"),
    )

    # Server configuration
    host: str = Field(
        default="127.0.0.1", validation_alias=AliasChoices("PIPESENTINEL_HOST", "HOST")
    )

    port: int = Field(
        default=8100,
        ge=1,
        le=65535,
        validation_alias=AliasChoices("PIPESENTINEL_PORT", "PORT"),
    )

    # Database configuration
    database_url: SecretStr = Field(
        validation_alias=AliasChoices("PIPESENTINEL_DATABASE_URL", "DATABASE_URL")
    )

    # Connection pool configuration
    db_pool_size: int = Field(
        default=3,
        ge=1,
        validation_alias=AliasChoices("PIPESENTINEL_DB_POOL_SIZE", "DB_POOL_SIZE"),
    )

    db_max_overflow: int = Field(
        default=2,
        ge=0,
        validation_alias=AliasChoices(
            "PIPESENTINEL_DB_MAX_OVERFLOW", "DB_MAX_OVERFLOW"
        ),
    )

    db_pool_timeout: int = Field(
        default=5, ge=1, le=60, validation_alias="PIPESENTINEL_DB_POOL_TIMEOUT"
    )
    db_connect_timeout: int = Field(
        default=3, ge=2, le=30, validation_alias="PIPESENTINEL_DB_CONNECT_TIMEOUT"
    )
    db_statement_timeout_ms: int = Field(
        default=3000,
        ge=100,
        le=60000,
        validation_alias="PIPESENTINEL_DB_STATEMENT_TIMEOUT_MS",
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

    @model_validator(mode="after")
    def validate_oidc_configuration(self) -> "Settings":
        issuer = self.oidc_issuer
        audience = self.oidc_audience
        if (issuer is None) != (audience is None):
            raise ValueError("OIDC issuer and audience must be configured together")
        if issuer is None:
            return self
        if not audience or not audience.strip():
            raise ValueError("OIDC audience must not be blank")
        parsed = urlsplit(issuer)
        if (
            parsed.scheme not in {"https", "http"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("OIDC issuer must be an absolute URL without credentials")
        local_hosts = {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme != "https" and not (
            self.environment == "development" and parsed.hostname in local_hosts
        ):
            raise ValueError("OIDC issuer must use HTTPS outside local development")
        if parsed.path.endswith("/"):
            raise ValueError("OIDC issuer must not end with a slash")
        return self


class MigrationSettings(BaseSettings):
    """Separate migrator credentials with canonical and legacy aliases.

    Within a source the prefixed alias wins. Source precedence stays Pydantic's:
    initialization arguments, process environment, dotenv, then defaults.
    No cached runtime settings or runtime URL is used for migrations.
    """

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
        populate_by_name=True,
    )
    migration_database_url: SecretStr = Field(
        validation_alias=AliasChoices(
            "PIPESENTINEL_MIGRATION_DATABASE_URL", "MIGRATION_DATABASE_URL"
        )
    )

    @field_validator("migration_database_url")
    @classmethod
    def validate_migration_database_url(cls, value: SecretStr) -> SecretStr:
        return Settings.validate_database_url(value)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
