"""Offline proposal rendering and destructive-operation guards; no database."""

import importlib.util
import re
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from pipesentinel.identity.models import OrganizationProvisioningRequest
from pipesentinel.platform.database.base import Base

ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / "migrations/proposals/0002_org_provisioning.py"
ARTIFACT = PROPOSAL.with_suffix(".sql")


def load_proposal():
    spec = importlib.util.spec_from_file_location("org_provisioning_proposal", PROPOSAL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def render_proposal():
    output = StringIO()
    context = MigrationContext.configure(
        dialect_name="postgresql",
        opts={
            "as_sql": True,
            "output_buffer": output,
            "target_metadata": Base.metadata,
            "transactional_ddl": True,
        },
    )
    with context.begin_transaction(), Operations.context(context):
        load_proposal().upgrade()
    normalized = (
        "\n".join(line.rstrip() for line in output.getvalue().splitlines()).rstrip()
        + "\n"
    )
    return (
        "-- PROPOSAL REVIEW ONLY. Alembic manages revision state after approved activation.\n"
        + normalized
    )


def test_proposal_is_not_an_executable_alembic_head():
    assert ScriptDirectory.from_config(
        Config(str(ROOT / "alembic.ini"))
    ).get_heads() == ["0001_foundation"]
    module = load_proposal()
    assert module.down_revision == "0001_foundation"
    assert module.revision == "0002_org_provisioning"


def test_offline_sql_matches_review_artifact_and_model_constraints():
    sql = render_proposal()
    assert sql == ARTIFACT.read_text(encoding="utf-8")
    assert sql.count("CREATE TABLE") == 1
    assert "GRANT " not in sql and "DROP " not in sql and "ALTER ROLE" not in sql
    assert "REVOKE ALL ON TABLE app.organization_provisioning_requests" in sql
    model_sql = str(
        CreateTable(OrganizationProvisioningRequest.__table__).compile(
            dialect=postgresql.dialect()
        )
    )
    for constraint in OrganizationProvisioningRequest.__table__.constraints:
        assert f"CONSTRAINT {constraint.name} " in sql
        assert f"CONSTRAINT {constraint.name} " in model_sql
    assert sql.count("ON DELETE RESTRICT") == 3


@pytest.mark.parametrize(
    "database,role",
    [
        ("pipesentinel", "pipesentinel_migrator"),
        ("pipesentinel_test_other", "pipesentinel_migrator"),
        ("pipesentinel_test", "pipesentinel_app"),
    ],
)
def test_wrong_target_or_role_stops_before_create(database, role, monkeypatch):
    module = load_proposal()
    binding = MagicMock()
    binding.execute.return_value.one.return_value = (database, role)
    monkeypatch.setenv("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES", "pipesentinel_test")
    monkeypatch.setenv(
        "PIPESENTINEL_TEST_ORGANIZATION_PROVISIONING_APPROVED", "pipesentinel_test"
    )
    with (
        patch.object(module.op, "get_context", return_value=MagicMock(as_sql=False)),
        patch.object(module.op, "get_bind", return_value=binding),
        patch.object(module.op, "create_table") as create,
        pytest.raises(RuntimeError),
    ):
        module.upgrade()
    create.assert_not_called()


def test_missing_explicit_approval_stops_before_create():
    module = load_proposal()
    binding = MagicMock()
    binding.execute.return_value.one.return_value = (
        "pipesentinel_test",
        "pipesentinel_migrator",
    )
    with (
        patch.object(module.op, "get_context", return_value=MagicMock(as_sql=False)),
        patch.object(module.op, "get_bind", return_value=binding),
        patch.object(module.op, "create_table") as create,
        pytest.raises(RuntimeError),
    ):
        module.upgrade()
    create.assert_not_called()


def test_nonempty_receipt_downgrade_is_refused():
    module = load_proposal()
    binding = MagicMock()
    binding.execute.return_value.scalar_one.return_value = True
    with (
        patch.object(module, "_confirmed_test_target"),
        patch.object(module.op, "get_context", return_value=MagicMock(as_sql=False)),
        patch.object(module.op, "get_bind", return_value=binding),
        patch.object(module.op, "drop_table") as drop,
        pytest.raises(RuntimeError, match="Nonempty"),
    ):
        module.downgrade()
    drop.assert_not_called()


def test_offline_downgrade_is_refused():
    module = load_proposal()
    with (
        patch.object(module.op, "get_context", return_value=MagicMock(as_sql=True)),
        pytest.raises(RuntimeError),
    ):
        module.downgrade()


def test_receipt_schema_has_actor_and_membership_guards():
    table = OrganizationProvisioningRequest.__table__
    assert {
        "creator_user_id",
        "request_key",
        "organization_id",
        "name",
        "slug",
        "id",
        "created_at",
    } == set(table.c.keys())
    assert all(not column.nullable for column in table.c)
    assert len(table.foreign_key_constraints) == 3
    assert all(
        foreign_key.ondelete == "RESTRICT"
        for foreign_key in table.foreign_key_constraints
    )


@pytest.mark.parametrize(
    "owner,flags", [("unexpected_owner", False), ("pipesentinel_migrator", True)]
)
def test_schema_owner_and_role_flags_are_checked(owner, flags, monkeypatch):
    module = load_proposal()
    binding = MagicMock()
    binding.execute.return_value.one.return_value = (
        "pipesentinel_test",
        "pipesentinel_migrator",
    )
    binding.execute.return_value.scalar_one.side_effect = [owner, flags]
    monkeypatch.setenv("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES", "pipesentinel_test")
    monkeypatch.setenv(
        "PIPESENTINEL_TEST_ORGANIZATION_PROVISIONING_APPROVED", "pipesentinel_test"
    )
    with (
        patch.object(module.op, "get_context", return_value=MagicMock(as_sql=False)),
        patch.object(module.op, "get_bind", return_value=binding),
        patch.object(module.op, "create_table") as create,
        pytest.raises(RuntimeError),
    ):
        module.upgrade()
    create.assert_not_called()


def test_empty_downgrade_locks_then_drops_only_receipts():
    module = load_proposal()
    binding = MagicMock()
    binding.execute.return_value.scalar_one.return_value = False
    with (
        patch.object(module, "_confirmed_test_target"),
        patch.object(module.op, "get_context", return_value=MagicMock(as_sql=False)),
        patch.object(module.op, "get_bind", return_value=binding),
        patch.object(module.op, "drop_table") as drop,
    ):
        module.downgrade()
    assert "LOCK TABLE" in str(binding.execute.call_args_list[0].args[0])
    drop.assert_called_once_with("organization_provisioning_requests", schema="app")


def test_proposed_grants_are_exact_column_capabilities_not_table_grants():
    sql = (PROPOSAL.parent / "0002_org_provisioning_grants.sql").read_text(
        encoding="utf-8"
    )
    grants = {
        " ".join(statement.split()) for statement in re.findall(r"GRANT\s+[^;]+;", sql)
    }
    assert grants == {
        "GRANT UPDATE (display_name) ON TABLE app.users TO pipesentinel_app;",
        "GRANT SELECT (id, status) ON TABLE app.organizations TO pipesentinel_app;",
        "GRANT INSERT (name, slug) ON TABLE app.organizations TO pipesentinel_app;",
        "GRANT SELECT (id, organization_id, user_id, role, status) ON TABLE app.organization_memberships TO pipesentinel_app;",
        "GRANT INSERT (organization_id, user_id, role) ON TABLE app.organization_memberships TO pipesentinel_app;",
        "GRANT SELECT (creator_user_id, request_key, name, slug, organization_id) ON TABLE app.organization_provisioning_requests TO pipesentinel_app;",
        "GRANT INSERT (creator_user_id, request_key, name, slug, organization_id) ON TABLE app.organization_provisioning_requests TO pipesentinel_app;",
    }
    assert "current_database() <> 'pipesentinel_test'" in sql
    assert "version_num = '0002_org_provisioning'" in sql
    assert "ALTER ROLE" not in sql and "ALL TABLES" not in sql
