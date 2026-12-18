"""Tests for PipeSentinel application configuration."""

import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from pipesentinel.platform.config import Settings, get_settings

VALID_DATABASE_URL = "postgresql+psycopg://test:test@localhost:55432/testdb"


# Environment isolation fixture


@pytest.fixture(autouse=True)
def isolate_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Prevent external environment variables affecting tests."""

    settings_variables = {
        "PIPESENTINEL_ENV",
        "LOG_LEVEL",
        "HOST",
        "PORT",
        "DATABASE_URL",
        "DB_POOL_SIZE",
        "DB_MAX_OVERFLOW",
    }

    for variable in list(os.environ):
        if variable.upper() in settings_variables:
            monkeypatch.delenv(variable, raising=False)


# Database URL validation tests


def test_valid_database_url() -> None:
    settings = Settings(
        _env_file=None,
        database_url=VALID_DATABASE_URL,
    )

    assert settings.database_url.get_secret_value() == VALID_DATABASE_URL


def test_empty_database_url() -> None:
    with pytest.raises(
        ValidationError,
        match="Database URL cannot be empty",
    ):
        Settings(_env_file=None, database_url="")


@pytest.mark.parametrize(
    ("database_url", "expected_error"),
    [
        (
            "hello",
            "Invalid database URL",
        ),
        (
            "mysql://test:test@localhost/db",
            "Unsupported database driver",
        ),
        (
            "postgresql+psycopg://test:test@/db",
            "Database hostname is required",
        ),
        (
            "postgresql+psycopg://localhost/db",
            "Database username is required",
        ),
        (
            "postgresql+psycopg://test:test@localhost",
            "Database name is required",
        ),
        (
            "postgresql+psycopg://test:test@localhost:70000/db",
            "Invalid database port",
        ),
    ],
    ids=[
        "malformed-url",
        "unsupported-driver",
        "missing-hostname",
        "missing-username",
        "missing-database",
        "invalid-port",
    ],
)
def test_invalid_database_urls(
    database_url: str,
    expected_error: str,
) -> None:
    with pytest.raises(
        ValidationError,
        match=expected_error,
    ):
        Settings(
            _env_file=None,
            database_url=database_url,
        )


# Server port boundary tests


@pytest.mark.parametrize("port", [1, 8100, 65535])
def test_valid_server_port(port: int) -> None:
    settings = Settings(
        _env_file=None,
        database_url=VALID_DATABASE_URL,
        port=port,
    )

    assert settings.port == port


@pytest.mark.parametrize("port", [-1, 0, 65536])
def test_invalid_server_port(port: int) -> None:
    with pytest.raises(ValidationError, match="port"):
        Settings(
            _env_file=None,
            database_url=VALID_DATABASE_URL,
            port=port,
        )


# Database connection pool boundary tests


@pytest.mark.parametrize("db_pool_size", [1, 3])
def test_valid_db_pool_size(db_pool_size: int) -> None:
    settings = Settings(
        _env_file=None,
        database_url=VALID_DATABASE_URL,
        db_pool_size=db_pool_size,
    )

    assert settings.db_pool_size == db_pool_size


@pytest.mark.parametrize("db_pool_size", [-1, 0])
def test_invalid_db_pool_size(db_pool_size: int) -> None:
    with pytest.raises(ValidationError, match="db_pool_size"):
        Settings(
            _env_file=None,
            database_url=VALID_DATABASE_URL,
            db_pool_size=db_pool_size,
        )


# Maximum overflow boundary tests


@pytest.mark.parametrize("db_max_overflow", [0, 2])
def test_valid_db_max_overflow(db_max_overflow: int) -> None:
    settings = Settings(
        _env_file=None,
        database_url=VALID_DATABASE_URL,
        db_max_overflow=db_max_overflow,
    )

    assert settings.db_max_overflow == db_max_overflow


@pytest.mark.parametrize("db_max_overflow", [-1])
def test_invalid_db_max_overflow(db_max_overflow: int) -> None:
    with pytest.raises(ValidationError, match="db_max_overflow"):
        Settings(
            _env_file=None,
            database_url=VALID_DATABASE_URL,
            db_max_overflow=db_max_overflow,
        )


# Default configuration tests


def test_default_configuration() -> None:
    settings = Settings(
        _env_file=None,
        database_url=VALID_DATABASE_URL,
    )

    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8100
    assert settings.db_pool_size == 3
    assert settings.db_max_overflow == 2


# Environment variable configuration tests


def test_environment_variable_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PIPESENTINEL_ENV", "testing")
    monkeypatch.setenv("PORT", "8200")
    monkeypatch.setenv("DB_POOL_SIZE", "5")

    settings = Settings(
        _env_file=None,
        database_url=VALID_DATABASE_URL,
    )

    assert settings.environment == "testing"
    assert settings.port == 8200
    assert settings.db_pool_size == 5


def test_database_url_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", VALID_DATABASE_URL)

    settings = Settings(_env_file=None)

    assert settings.database_url.get_secret_value() == VALID_DATABASE_URL


# Environment file loading tests


def test_environment_file_loading(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"

    env_file.write_text(
        f"DATABASE_URL={VALID_DATABASE_URL}\n"
        "PIPESENTINEL_ENV=testing\n"
        "PORT=8300\n"
        "DB_POOL_SIZE=4\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.environment == "testing"
    assert settings.port == 8300
    assert settings.db_pool_size == 4
    assert settings.database_url.get_secret_value() == VALID_DATABASE_URL


# Secret masking tests


def test_database_url_secret_masking() -> None:
    settings = Settings(
        _env_file=None,
        database_url=VALID_DATABASE_URL,
    )

    assert VALID_DATABASE_URL not in repr(settings)
    assert VALID_DATABASE_URL not in str(settings)
    assert str(settings.database_url) == "**********"


# Settings caching tests


def test_settings_caching(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    env_file = tmp_path / ".env"

    env_file.write_text(
        f"DATABASE_URL={VALID_DATABASE_URL}\n",
        encoding="utf-8",
    )

    monkeypatch.setitem(
        Settings.model_config,
        "env_file",
        env_file,
    )

    get_settings.cache_clear()

    try:
        first_settings = get_settings()
        second_settings = get_settings()

        assert first_settings is second_settings
    finally:
        get_settings.cache_clear()
