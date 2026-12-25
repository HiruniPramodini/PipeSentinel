"""Opt-in real PostgreSQL tests, never the normal development database.

Owner provisions an isolated database/schema and migration/runtime logins.
No role/credential/cluster changes or database creation are performed here.
"""

import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session, undefer

from pipesentinel.platform.database import models as m
from pipesentinel.platform.database.base import Base
from pipesentinel.platform.database.safety import validate_test_targets
from pipesentinel.platform.database.session import build_session_factory

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def database() -> Iterator[tuple[Engine, Engine, Config]]:
    migration = os.environ.get("PIPESENTINEL_TEST_MIGRATION_DATABASE_URL")
    runtime = os.environ.get("PIPESENTINEL_TEST_DATABASE_URL")
    if not migration or not runtime:
        pytest.skip("Explicit isolated PostgreSQL test URLs are not configured")
    urls = validate_test_targets(
        migration, runtime, os.environ.get("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES")
    )
    engines = [
        create_engine(
            url,
            echo=False,
            hide_parameters=True,
            connect_args={
                "connect_timeout": 3,
                "options": "-c statement_timeout=5000 -c lock_timeout=3000",
            },
        )
        for url in urls
    ]
    try:
        # Verify BOTH actual identities before Alembic can write anything.
        for engine, expected_role in zip(
            engines, ("pipesentinel_migrator", "pipesentinel_app"), strict=True
        ):
            with engine.connect() as connection:
                if connection.execute(
                    text("SELECT current_database(), current_user")
                ).one() != (urls[0].database, expected_role):
                    raise RuntimeError("Actual test database/role identity mismatch")
                flags = connection.execute(
                    text(
                        "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls "
                        "FROM pg_roles WHERE rolname=current_user"
                    )
                ).scalar_one()
                if flags:
                    raise RuntimeError("Restricted test database login required")
        with engines[0].connect() as connection:
            assert connection.execute(
                text("SELECT current_database(), current_user")
            ).one() == (urls[0].database, "pipesentinel_migrator")
            assert inspect(connection).get_schema_names().count("app") == 1
            tables = set(inspect(connection).get_table_names(schema="app"))
            expected = {table.name for table in Base.metadata.tables.values()}
            if not tables <= expected | {"alembic_version"}:
                raise RuntimeError("Unexpected table inventory; stop")
            # Roundtrip tests require a disposable database without existing records.
            for name in sorted(tables - {"alembic_version"}):
                if connection.execute(
                    text(f'SELECT EXISTS (SELECT 1 FROM app."{name}" LIMIT 1)')
                ).scalar_one():
                    raise RuntimeError("Unexpected data; stop")
        config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
        # This module exclusively owns its environment mutation, restored on exit.
        migration_keys = (
            "PIPESENTINEL_MIGRATION_DATABASE_URL",
            "MIGRATION_DATABASE_URL",
        )
        old = {key: os.environ.get(key) for key in migration_keys}
        for key in migration_keys:
            os.environ[key] = migration
        try:
            command.upgrade(config, "head")
            yield engines[0], engines[1], config
        finally:
            for key, value in old.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
    finally:
        for engine in engines:
            engine.dispose()


@pytest.fixture
def session(database: tuple[Engine, Engine, Config]) -> Iterator[Session]:
    with database[0].connect() as connection:
        transaction = connection.begin()
        with Session(
            bind=connection,
            autoflush=False,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        ) as current:
            yield current
        transaction.rollback()


def graph(
    session: Session, suffix: str
) -> tuple[
    m.Organization,
    m.Workspace,
    m.Pipeline,
    m.OrganizationMembership,
    m.ProducerCredential,
]:
    org = m.Organization(name="Organization", slug=f"org-{suffix}")
    user = m.User(display_name="Member")
    session.add_all([org, user])
    session.flush()
    workspace = m.Workspace(
        organization_id=org.id, name="Production", slug="production"
    )
    member = m.OrganizationMembership(
        organization_id=org.id, user_id=user.id, role="member"
    )
    session.add_all([workspace, member])
    session.flush()
    pipeline = m.Pipeline(
        organization_id=org.id,
        workspace_id=workspace.id,
        name="Batch",
        slug="batch",
        external_id="shared-external",
        pipeline_type="data",
    )
    credential = m.ProducerCredential(
        organization_id=org.id,
        workspace_id=workspace.id,
        name="Test fixture",
        public_key_id=f"fixture-{suffix}",
        secret_verifier=b"synthetic-test-verifier",
        verifier_version=1,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    session.add_all([pipeline, credential])
    session.flush()
    return org, workspace, pipeline, member, credential


def test_connectivity_and_metadata(database: tuple[Engine, Engine, Config]) -> None:
    # Exercise env.py's own schema reflection, not only this test connection.
    command.check(database[2])
    with database[0].connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1
        # Avoid treating app search_path as an alternative unmanaged schema.
        connection.execute(text("SET LOCAL search_path TO public"))
        context = MigrationContext.configure(
            connection,
            opts={
                "include_schemas": True,
                "compare_type": True,
                "compare_server_default": True,
                "include_object": lambda obj, name, kind, reflected, compare: (
                    name != "alembic_version"
                ),
            },
        )
        assert compare_metadata(context, Base.metadata) == []
        assert (
            connection.execute(
                text("SELECT version_num FROM app.alembic_version")
            ).scalar_one()
            == "0001_foundation"
        )


def test_commit_persistence_and_exception_rollback(
    database: tuple[Engine, Engine, Config],
) -> None:
    factory = build_session_factory(database[0])
    key = uuid4()
    try:
        with factory() as session, session.begin():
            session.add(
                m.Organization(id=key, name="Commit test", slug=f"commit-{key}")
            )
        with factory() as session:
            assert session.get(m.Organization, key) is not None
        rolled_back = uuid4()
        with (
            pytest.raises(ValueError, match="rollback"),
            factory() as session,
            session.begin(),
        ):
            session.add(
                m.Organization(
                    id=rolled_back, name="Rollback test", slug=f"rollback-{rolled_back}"
                )
            )
            session.flush()
            raise ValueError("rollback")
        with factory() as session:
            assert session.get(m.Organization, rolled_back) is None
    finally:
        with factory() as session, session.begin():
            row = session.get(m.Organization, key)
            if row is not None:
                session.delete(row)


def test_shared_external_ids_and_relationships(session: Session) -> None:
    first = graph(session, "first")
    second = graph(session, "second")
    assert first[2].external_id == second[2].external_id
    session.add(
        m.WorkspaceMembership(
            organization_id=first[0].id,
            workspace_id=first[1].id,
            organization_membership_id=first[3].id,
            role="viewer",
        )
    )
    session.add(
        m.ProducerCredentialScope(
            organization_id=first[0].id,
            workspace_id=first[1].id,
            credential_id=first[4].id,
            pipeline_id=first[2].id,
            permission="observations:write",
        )
    )
    session.flush()
    assert first[2].workspace.id == first[1].id
    assert first[0].created_at.tzinfo is not None
    first[0].name = "Updated"
    session.flush()
    session.refresh(first[0])
    assert first[0].updated_at.tzinfo is not None


@pytest.mark.parametrize(
    "case", ["membership", "pipeline-id", "workspace-slug", "workspace-grant", "scope"]
)
def test_duplicate_constraints(session: Session, case: str) -> None:
    org, workspace, pipeline, membership, credential = graph(session, "duplicate")
    if case == "membership":
        duplicate = m.OrganizationMembership(
            organization_id=org.id, user_id=membership.user_id, role="member"
        )
    elif case == "pipeline-id":
        duplicate = m.Pipeline(
            organization_id=org.id,
            workspace_id=workspace.id,
            name="Other",
            slug="other",
            external_id=pipeline.external_id,
            pipeline_type="ml",
        )
    elif case == "workspace-slug":
        duplicate = m.Workspace(
            organization_id=org.id, name="Other", slug=workspace.slug
        )
    elif case == "workspace-grant":
        args = {
            "organization_id": org.id,
            "workspace_id": workspace.id,
            "organization_membership_id": membership.id,
            "role": "viewer",
        }
        session.add(m.WorkspaceMembership(**args))
        session.flush()
        duplicate = m.WorkspaceMembership(**args)
    else:
        args = {
            "organization_id": org.id,
            "workspace_id": workspace.id,
            "credential_id": credential.id,
            "pipeline_id": pipeline.id,
            "permission": "observations:write",
        }
        session.add(m.ProducerCredentialScope(**args))
        session.flush()
        duplicate = m.ProducerCredentialScope(**args)
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(duplicate)
        session.flush()


@pytest.mark.parametrize(
    "case",
    [
        "pipeline",
        "workspace-membership",
        "credential",
        "scope-pipeline",
        "scope-credential",
    ],
)
def test_mismatched_ownership_rejected(session: Session, case: str) -> None:
    org, workspace, pipeline, _membership, credential = graph(session, "one")
    other = graph(session, "two")
    if case == "pipeline":
        row = m.Pipeline(
            organization_id=org.id,
            workspace_id=other[1].id,
            name="Bad",
            slug="bad",
            external_id="bad",
            pipeline_type="data",
        )
    elif case == "workspace-membership":
        row = m.WorkspaceMembership(
            organization_id=org.id,
            workspace_id=workspace.id,
            organization_membership_id=other[3].id,
            role="viewer",
        )
    elif case == "credential":
        row = m.ProducerCredential(
            organization_id=org.id,
            workspace_id=other[1].id,
            name="Bad",
            public_key_id="bad",
            secret_verifier=b"synthetic",
            verifier_version=1,
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    else:
        row = m.ProducerCredentialScope(
            organization_id=org.id,
            workspace_id=workspace.id,
            credential_id=other[4].id if case == "scope-credential" else credential.id,
            pipeline_id=other[2].id if case == "scope-pipeline" else pipeline.id,
            permission="observations:write",
        )
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(row)
        session.flush()


@pytest.mark.parametrize("field,value", [("role", "root"), ("status", "unknown")])
def test_membership_checks(session: Session, field: str, value: str) -> None:
    member = graph(session, "check")[3]
    with pytest.raises(IntegrityError), session.begin_nested():
        setattr(member, field, value)
        session.flush()


@pytest.mark.parametrize(
    "field,value",
    [("name", None), ("name", " "), ("slug", "Bad Slug"), ("status", "unknown")],
)
def test_organization_required_and_checks(
    session: Session, field: str, value: str | None
) -> None:
    values = {"name": "Valid", "slug": "valid", field: value}
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(m.Organization(**values))
        session.flush()


@pytest.mark.parametrize("case", ["expiry", "version", "revocation", "empty-verifier"])
def test_credential_checks(session: Session, case: str) -> None:
    credential = graph(session, "credential")[4]
    with pytest.raises(IntegrityError), session.begin_nested():
        if case == "expiry":
            credential.expires_at = credential.created_at
        elif case == "version":
            credential.verifier_version = 0
        elif case == "revocation":
            credential.status = "revoked"
        else:
            credential.secret_verifier = b""
        session.flush()


def test_restrict_delete_and_deferred_verifier(session: Session) -> None:
    org, _, _, _, credential = graph(session, "restrict")
    session.expunge(credential)
    fetched = session.scalars(select(m.ProducerCredential)).one()
    from sqlalchemy.exc import InvalidRequestError

    with pytest.raises(InvalidRequestError):
        _ = fetched.secret_verifier
    assert (
        session.scalars(
            select(m.ProducerCredential).options(
                undefer(m.ProducerCredential.secret_verifier)
            )
        )
        .one()
        .secret_verifier
        == b"synthetic-test-verifier"
    )
    with pytest.raises(IntegrityError), session.begin_nested():
        session.delete(org)
        session.flush()


def test_runtime_privileges_fail_closed(
    database: tuple[Engine, Engine, Config],
) -> None:
    with database[1].connect() as connection:
        assert (
            connection.execute(text("SELECT current_user")).scalar_one()
            == "pipesentinel_app"
        )
        flags = connection.execute(
            text(
                "SELECT rolsuper,rolcreatedb,rolcreaterole,rolbypassrls FROM pg_roles WHERE rolname=current_user"
            )
        ).one()
        assert flags == (False, False, False, False)
        assert not connection.execute(
            text("SELECT has_schema_privilege(current_user,'app','CREATE')")
        ).scalar_one()
        for table in Base.metadata.tables.values():
            for action in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                assert not connection.execute(
                    text("SELECT has_table_privilege(current_user,:table,:action)"),
                    {"table": f"app.{table.name}", "action": action},
                ).scalar_one()
    with database[1].connect() as connection, pytest.raises(DBAPIError):
        connection.execute(text("SELECT secret_verifier FROM app.producer_credentials"))


def test_disposable_migration_roundtrip(
    database: tuple[Engine, Engine, Config],
) -> None:
    identity_reads_approved = (
        os.environ.get("PIPESENTINEL_TEST_IDENTITY_READ_APPROVED")
        == "pipesentinel_test"
    )
    provisioning_approved = (
        os.environ.get("PIPESENTINEL_TEST_PROVISIONING_APPROVED") == "pipesentinel_test"
    )
    if provisioning_approved and not identity_reads_approved:
        raise RuntimeError("Provisioning test approval requires the identity-read gate")
    if identity_reads_approved:
        with database[0].connect() as connection:
            assert connection.execute(
                text("SELECT current_database()")
            ).scalar_one() == ("pipesentinel_test")
    command.downgrade(database[2], "base")
    with database[0].connect() as connection:
        assert set(inspect(connection).get_table_names(schema="app")) == {
            "alembic_version"
        }
    command.upgrade(database[2], "head")
    # The guarded empty-table roundtrip recreates tables with closed ACLs.
    # Restore approved read columns on the exact target. INSERT columns below
    # require the separate provisioning grant/test-execution approval gate.
    if identity_reads_approved:
        with database[0].begin() as connection:
            assert connection.execute(
                text("SELECT current_database()")
            ).scalar_one() == ("pipesentinel_test")
            connection.execute(
                text(
                    "GRANT SELECT (issuer, subject, user_id) "
                    "ON TABLE app.user_identities TO pipesentinel_app"
                )
            )
            connection.execute(
                text("GRANT SELECT (id, status) ON TABLE app.users TO pipesentinel_app")
            )
            # Requires separate approval of these exact column grants and committed
            # provisioning tests before setting the write gate.
            if provisioning_approved:
                connection.execute(
                    text(
                        "GRANT INSERT (display_name) ON TABLE app.users TO pipesentinel_app"
                    )
                )
                connection.execute(
                    text(
                        "GRANT INSERT (user_id, issuer, subject) "
                        "ON TABLE app.user_identities TO pipesentinel_app"
                    )
                )
    with database[0].connect() as connection:
        assert len(inspect(connection).get_table_names(schema="app")) == 10
