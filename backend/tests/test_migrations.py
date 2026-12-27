"""Offline migration guards and SQL artifact review, without a database."""

from io import StringIO
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

ROOT = Path(__file__).resolve().parents[1]


def test_initial_revision_and_offline_sql(monkeypatch: pytest.MonkeyPatch) -> None:
    output = StringIO()
    config = Config(str(ROOT / "alembic.ini"), output_buffer=output)
    assert ScriptDirectory.from_config(config).get_heads() == ["0002_org_provisioning"]
    monkeypatch.setenv(
        "MIGRATION_DATABASE_URL",
        "postgresql+psycopg://pipesentinel_migrator:dummy@127.0.0.1:15432/pipesentinel",
    )
    command.upgrade(config, "0001_foundation", sql=True)
    sql = output.getvalue()
    assert sql.count("CREATE TABLE app.") == 10  # nine models + Alembic version
    assert "CREATE SCHEMA" not in sql
    assert "CREATE ROLE" not in sql
    assert "ALTER ROLE" not in sql
    assert "DROP TABLE" not in sql
    assert "GRANT " not in sql
    assert "ON DELETE RESTRICT" in sql
    assert "REVOKE ALL ON TABLE app.producer_credentials" in sql
    assert "dummy" not in sql
    artifact = (ROOT / "migrations/0001_foundation.sql").read_text(encoding="utf-8")
    assert [line.rstrip() for line in sql.splitlines()] == artifact.splitlines()


def test_prepared_head_sql_is_additive_and_has_no_runtime_grants(monkeypatch):
    output = StringIO()
    config = Config(str(ROOT / "alembic.ini"), output_buffer=output)
    monkeypatch.setenv(
        "MIGRATION_DATABASE_URL",
        "postgresql+psycopg://pipesentinel_migrator:dummy@127.0.0.1:15432/pipesentinel_test",
    )
    command.upgrade(config, "head", sql=True)
    sql = output.getvalue()
    assert sql.count("CREATE TABLE app.") == 11
    assert sql.count("CREATE FUNCTION app.lock_provisioning_actor") == 1
    assert "GRANT " not in sql and "DROP " not in sql
    assert "0002_org_provisioning" in sql


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://pipesentinel_app:dummy@127.0.0.1/pipesentinel",
        "postgresql+psycopg://pipesentinel_admin:dummy@127.0.0.1/pipesentinel",
        "postgresql+psycopg://pipesentinel_migrator:dummy@remote.invalid/pipesentinel",
        "postgresql+psycopg://pipesentinel_migrator:dummy@127.0.0.1/unrelated",
        "postgresql+psycopg://pipesentinel_migrator:dummy@127.0.0.1/pipesentinel_test?dbname=pipesentinel",
    ],
)
def test_migration_target_guard(monkeypatch: pytest.MonkeyPatch, url: str) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", url)
    with pytest.raises(RuntimeError, match="migration role required"):
        command.upgrade(Config(str(ROOT / "alembic.ini")), "head", sql=True)
