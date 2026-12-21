"""Regression tests that fail before connecting to unsafe integration targets."""

import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pipesentinel.platform.database.safety import validate_test_targets

MIGRATION = "postgresql+psycopg://pipesentinel_migrator:dummy@127.0.0.1:55432/"
RUNTIME = "postgresql+psycopg://pipesentinel_app:dummy@127.0.0.1:55432/"


@pytest.mark.parametrize("database", ["pipesentinel_test", "pipesentinel_test_phase02"])
def test_accept_explicit_disposable_target(database: str) -> None:
    urls = validate_test_targets(MIGRATION + database, RUNTIME + database, database)
    assert urls[0].database == urls[1].database == database


@pytest.mark.parametrize(
    "migration,runtime,consent",
    [
        (MIGRATION + "pipesentinel", RUNTIME + "pipesentinel", "pipesentinel"),
        (
            MIGRATION + "pipesentinel_test",
            RUNTIME + "pipesentinel",
            "pipesentinel_test",
        ),
        (MIGRATION + "pipesentinel_test", RUNTIME + "pipesentinel_test", None),
        (MIGRATION + "pipesentinel_test", RUNTIME + "pipesentinel_test", "yes"),
        (
            MIGRATION + "pipesentinel_test?dbname=pipesentinel",
            RUNTIME + "pipesentinel_test",
            "pipesentinel_test",
        ),
        (
            MIGRATION + "pipesentinel_test",
            RUNTIME + "pipesentinel_test?dbname=pipesentinel",
            "pipesentinel_test",
        ),
        (
            MIGRATION + "pipesentinel_test?host=remote.invalid",
            RUNTIME + "pipesentinel_test",
            "pipesentinel_test",
        ),
        (
            MIGRATION.replace("127.0.0.1", "remote.invalid") + "pipesentinel_test",
            RUNTIME + "pipesentinel_test",
            "pipesentinel_test",
        ),
        (
            MIGRATION.replace("55432", "55433") + "pipesentinel_test",
            RUNTIME + "pipesentinel_test",
            "pipesentinel_test",
        ),
        (
            MIGRATION.replace("pipesentinel_migrator", "pipesentinel_admin")
            + "pipesentinel_test",
            RUNTIME + "pipesentinel_test",
            "pipesentinel_test",
        ),
        (
            MIGRATION + "pipesentinel_test",
            RUNTIME.replace("pipesentinel_app", "pipesentinel_migrator")
            + "pipesentinel_test",
            "pipesentinel_test",
        ),
        (
            "not-a-url-with-private-data",
            RUNTIME + "pipesentinel_test",
            "pipesentinel_test",
        ),
    ],
)
def test_reject_unsafe_targets_without_secret_details(
    migration: str, runtime: str, consent: str | None
) -> None:
    with pytest.raises(ValueError) as failure:
        validate_test_targets(migration, runtime, consent)
    assert "dummy" not in str(failure.value)
    assert "private-data" not in str(failure.value)


def revision():
    file = (
        Path(__file__).resolve().parents[1] / "migrations/versions/0001_foundation.py"
    )
    spec = importlib.util.spec_from_file_location("foundation_revision", file)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "database,consent",
    [
        ("pipesentinel", "pipesentinel"),
        ("pipesentinel_test", None),
        ("pipesentinel_test", "pipesentinel_test_other"),
    ],
)
def test_downgrade_cannot_target_development_or_without_consent(
    monkeypatch: pytest.MonkeyPatch, database: str, consent: str | None
) -> None:
    module = revision()
    if consent is not None:
        monkeypatch.setenv("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES", consent)
    operation = MagicMock()
    operation.get_context.return_value.as_sql = False
    operation.get_bind.return_value.execute.return_value.scalar_one.return_value = (
        database
    )
    with patch.object(module, "op", operation), pytest.raises(RuntimeError):
        module.downgrade()
    operation.drop_table.assert_not_called()


def test_downgrade_refuses_any_existing_record(monkeypatch: pytest.MonkeyPatch) -> None:
    module = revision()
    monkeypatch.setenv("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES", "pipesentinel_test")
    operation = MagicMock()
    operation.get_context.return_value.as_sql = False
    operation.get_bind.return_value.execute.return_value.scalar_one.side_effect = [
        "pipesentinel_test",
        True,
    ]
    with (
        patch.object(module, "op", operation),
        pytest.raises(RuntimeError, match="Nonempty"),
    ):
        module.downgrade()
    operation.drop_table.assert_not_called()


def test_test_runner_passes_secrets_only_in_child_environment(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    file = Path(__file__).resolve().parents[1] / "scripts/run_postgres_tests.py"
    spec = importlib.util.spec_from_file_location("postgres_test_runner", file)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setenv(
        "PIPESENTINEL_MIGRATION_DATABASE_URL", MIGRATION + "pipesentinel"
    )
    monkeypatch.setenv("PIPESENTINEL_DATABASE_URL", RUNTIME + "pipesentinel")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(file),
            "--database",
            "pipesentinel_test",
            "--allow-schema-changes",
            "pipesentinel_test",
            "--",
            "-m",
            "integration",
            "-q",
        ],
    )
    with (
        patch.object(module.subprocess, "run") as run,
    ):
        run.return_value.returncode = 0
        assert module.main() == 0
    options = run.call_args.kwargs
    assert (
        options["env"]["PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES"] == "pipesentinel_test"
    )
    assert (
        options["env"]["PIPESENTINEL_TEST_DATABASE_URL"]
        == RUNTIME + "pipesentinel_test"
    )
    assert (
        options["env"]["PIPESENTINEL_TEST_MIGRATION_DATABASE_URL"]
        == MIGRATION + "pipesentinel_test"
    )
    assert run.call_args.args[0][-3:] == ["-m", "integration", "-q"]
    assert "dummy" not in capsys.readouterr().out


def test_test_runner_refuses_development_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    file = Path(__file__).resolve().parents[1] / "scripts/run_postgres_tests.py"
    spec = importlib.util.spec_from_file_location("unsafe_test_runner", file)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setenv(
        "PIPESENTINEL_MIGRATION_DATABASE_URL", MIGRATION + "pipesentinel"
    )
    monkeypatch.setenv("PIPESENTINEL_DATABASE_URL", RUNTIME + "pipesentinel")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(file),
            "--database",
            "pipesentinel",
            "--allow-schema-changes",
            "pipesentinel",
        ],
    )
    with (
        patch.object(module.subprocess, "run") as run,
    ):
        assert module.main() == 2
    run.assert_not_called()
