"""Head approval must fail before any fixture restoration SQL is issued."""

import importlib.util
from pathlib import Path
from unittest.mock import MagicMock

import pytest


def contract():
    path = Path(__file__).parent / "integration/_organization_contract.py"
    spec = importlib.util.spec_from_file_location("head_contract", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MARKERS = (
    "PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES",
    "PIPESENTINEL_TEST_IDENTITY_READ_APPROVED",
    "PIPESENTINEL_TEST_PROVISIONING_APPROVED",
    "PIPESENTINEL_TEST_ORGANIZATION_PROVISIONING_APPROVED",
)


@pytest.mark.parametrize("missing", MARKERS)
def test_missing_head_approval_cannot_restore_grants(monkeypatch, missing):
    for name in MARKERS:
        monkeypatch.setenv(name, "pipesentinel_test")
    monkeypatch.delenv(missing)
    connection = MagicMock()
    with pytest.raises(RuntimeError):
        contract().restore_reviewed_grants(connection)
    connection.execute.assert_not_called()


@pytest.mark.parametrize(
    "target,role",
    [
        ("pipesentinel", "pipesentinel_migrator"),
        ("pipesentinel_test_other", "pipesentinel_migrator"),
        ("pipesentinel_test", "pipesentinel_app"),
    ],
)
def test_wrong_actual_target_cannot_restore_grants(monkeypatch, target, role):
    for name in MARKERS:
        monkeypatch.setenv(name, "pipesentinel_test")
    connection = MagicMock()
    connection.execute.return_value.one.return_value = (target, role)
    with pytest.raises(AssertionError):
        contract().restore_reviewed_grants(connection)
    assert len(connection.execute.call_args_list) == 1
    assert str(connection.execute.call_args.args[0]).startswith("SELECT ")
