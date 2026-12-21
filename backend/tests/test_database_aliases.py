"""Canonical database settings must beat stale aliases in the same source."""

from io import StringIO
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError

from pipesentinel.platform.config import MigrationSettings, Settings

MIGRATION = (
    "postgresql+psycopg://pipesentinel_migrator:synthetic@127.0.0.1:55432/pipesentinel"
)
OTHER = "postgresql+psycopg://other:synthetic@127.0.0.1:55432/pipesentinel"


def test_migration_canonical_dotenv_beats_stale_legacy(tmp_path: Path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        f"MIGRATION_DATABASE_URL={OTHER}\nPIPESENTINEL_MIGRATION_DATABASE_URL={MIGRATION}\n",
        encoding="utf-8",
    )
    settings = MigrationSettings(_env_file=dotenv)
    assert settings.migration_database_url.get_secret_value() == MIGRATION
    assert MIGRATION not in repr(settings)
    assert MIGRATION not in settings.model_dump_json()


def test_migration_environment_source_and_alias_precedence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        f"PIPESENTINEL_MIGRATION_DATABASE_URL={MIGRATION}\n", encoding="utf-8"
    )
    monkeypatch.setenv("MIGRATION_DATABASE_URL", OTHER)
    assert (
        MigrationSettings(_env_file=dotenv).migration_database_url.get_secret_value()
        == OTHER
    )
    monkeypatch.setenv("PIPESENTINEL_MIGRATION_DATABASE_URL", MIGRATION)
    assert (
        MigrationSettings(_env_file=dotenv).migration_database_url.get_secret_value()
        == MIGRATION
    )
    assert (
        MigrationSettings(
            _env_file=dotenv, migration_database_url=OTHER
        ).migration_database_url.get_secret_value()
        == OTHER
    )


def test_migration_url_is_required_and_driver_validated() -> None:
    with pytest.raises(ValidationError):
        MigrationSettings(_env_file=None)
    with pytest.raises(ValidationError):
        MigrationSettings(
            _env_file=None, migration_database_url="mysql://user:synthetic@localhost/db"
        )


def test_runtime_canonical_environment_beats_legacy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", OTHER)
    monkeypatch.setenv("PIPESENTINEL_DATABASE_URL", MIGRATION)
    assert Settings(_env_file=None).database_url.get_secret_value() == MIGRATION


def test_alembic_uses_canonical_alias_over_stale_legacy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", OTHER)
    monkeypatch.setenv("PIPESENTINEL_MIGRATION_DATABASE_URL", MIGRATION)
    output = StringIO()
    config = Config(
        str(Path(__file__).resolve().parents[1] / "alembic.ini"), output_buffer=output
    )
    command.upgrade(config, "head", sql=True)
    assert "CREATE TABLE app.organizations" in output.getvalue()
    assert "synthetic" not in output.getvalue()
