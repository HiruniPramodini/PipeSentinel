"""Configuration precedence and redaction regressions."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from pipesentinel.platform.config import Settings

URL = "postgresql+psycopg://dummy:dummy@localhost/unit"


def test_database_url_required() -> None:
    with pytest.raises(ValidationError, match="PIPESENTINEL_DATABASE_URL"):
        Settings()


def test_canonical_env_names_and_precedence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(f"DATABASE_URL={URL}\nPIPESENTINEL_PORT=8101\n", encoding="utf-8")
    monkeypatch.setenv("PIPESENTINEL_PORT", "8102")
    monkeypatch.setenv("PORT", "8999")
    monkeypatch.setenv("PIPESENTINEL_DB_POOL_SIZE", "4")
    monkeypatch.setenv("PIPESENTINEL_DB_MAX_OVERFLOW", "0")
    monkeypatch.setenv("PIPESENTINEL_HOST", "localhost")
    monkeypatch.setenv("PIPESENTINEL_LOG_LEVEL", "WARNING")
    settings = Settings(_env_file=dotenv)
    assert settings.port == 8102
    assert settings.host == "localhost"
    assert settings.log_level == "WARNING"
    assert settings.db_pool_size == 4
    assert settings.db_max_overflow == 0
    assert Settings(_env_file=dotenv, port=8103).port == 8103


@pytest.mark.parametrize(
    "field,value",
    [
        ("db_pool_timeout", 0),
        ("db_pool_timeout", 61),
        ("db_connect_timeout", 1),
        ("db_connect_timeout", 31),
        ("db_statement_timeout_ms", 99),
        ("db_statement_timeout_ms", 60001),
        ("environment", "unsupported"),
        ("log_level", "SECRETS"),
    ],
)
def test_invalid_runtime_settings(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        Settings(database_url=URL, **{field: value})


def test_error_string_redacts_rejected_secret_url() -> None:
    secret = "mysql://user:never-display-this@localhost/db"
    with pytest.raises(ValidationError) as failure:
        Settings(database_url=secret)
    assert "never-display-this" not in str(failure.value)
    configured = Settings(database_url=URL)
    assert URL not in configured.model_dump_json()


def test_template_has_no_actual_database_password() -> None:
    template = Path(__file__).resolve().parents[2] / ".env.example"
    password = next(
        line
        for line in template.read_text(encoding="utf-8").splitlines()
        if line.startswith("POSTGRES_PASSWORD=")
    )
    assert password == "POSTGRES_PASSWORD=<set-local-postgres-admin-password>"
