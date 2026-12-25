"""Opt-in PostgreSQL resolution tests; no DDL, grants, commits or dotenv loading.

Use existing explicit test URLs/consent only. Migrator tests use synthetic records
inside an outer rollback transaction; they do NOT prove runtime access. Runtime
projection success is a separate, approval-gated test on the empty mapping lookup.
"""

import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, insert, inspect, select, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import (
    AccountNotProvisioned,
    AccountUnavailable,
    IdentityResolutionUnavailable,
)
from pipesentinel.identity.models import User, UserIdentity
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.services import resolve_account
from pipesentinel.platform.database.base import Base
from pipesentinel.platform.database.safety import validate_test_targets

pytestmark = pytest.mark.integration
ISSUER = "https://resolution.example/Realm"


@pytest.fixture(scope="module")
def resolution_engines() -> Iterator[tuple[Engine, Engine]]:
    migration = os.environ.get("PIPESENTINEL_TEST_MIGRATION_DATABASE_URL")
    runtime = os.environ.get("PIPESENTINEL_TEST_DATABASE_URL")
    if not migration or not runtime:
        pytest.skip("Explicit isolated PostgreSQL test URLs are not configured")
    urls = validate_test_targets(
        migration, runtime, os.environ.get("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES")
    )
    engines = tuple(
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
    )
    try:
        for engine, role in zip(
            engines, ("pipesentinel_migrator", "pipesentinel_app"), strict=True
        ):
            with engine.connect() as connection:
                assert connection.execute(
                    text("SELECT current_database(), current_user")
                ).one() == (urls[0].database, role)
                assert not connection.execute(
                    text(
                        "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls "
                        "FROM pg_roles WHERE rolname=current_user"
                    )
                ).scalar_one()
        with engines[0].connect() as connection:
            # Register all metadata for a complete closed inventory, without DDL.
            from pipesentinel.platform.database import models  # noqa: F401

            assert set(inspect(connection).get_table_names(schema="app")) == {
                table.name for table in Base.metadata.tables.values()
            } | {"alembic_version"}
            assert connection.execute(
                text("SELECT version_num FROM app.alembic_version")
            ).scalars().all() == ["0001_foundation"]
            for table in Base.metadata.sorted_tables:
                assert (
                    connection.execute(
                        select(func.count()).select_from(table)
                    ).scalar_one()
                    == 0
                ), "Unexpected test records; stop"
        yield engines[0], engines[1]
    finally:
        for engine in engines:
            engine.dispose()


@pytest.fixture
def resolution_connection(resolution_engines) -> Iterator[Connection]:
    with resolution_engines[0].connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()


def seed_identity(connection, *, status="active", issuer=ISSUER, subject="Subject"):
    user_id = uuid4()
    connection.execute(
        insert(User).values(
            id=user_id,
            display_name="Synthetic resolution user",
            email="shared@example.invalid",
            status=status,
        )
    )
    connection.execute(
        insert(UserIdentity).values(user_id=user_id, issuer=issuer, subject=subject)
    )
    return user_id


def resolve_on_connection(connection, principal):
    with Session(
        bind=connection, autoflush=False, join_transaction_mode="create_savepoint"
    ) as session:
        try:
            return resolve_account(session, principal)
        finally:
            assert not session.in_transaction()
            assert not session.new and not session.dirty and not session.deleted


def test_postgres_exact_resolution_is_repeatable_and_read_only(resolution_connection):
    user_id = seed_identity(resolution_connection)
    principal = VerifiedPrincipal(ISSUER, "Subject")
    for _ in range(2):
        assert (
            resolve_on_connection(resolution_connection, principal).user_id == user_id
        )
    for model in (User, UserIdentity):
        assert (
            resolution_connection.execute(
                select(func.count()).select_from(model)
            ).scalar_one()
            == 1
        )


@pytest.mark.parametrize(
    "principal",
    [
        VerifiedPrincipal(ISSUER, "unknown"),
        VerifiedPrincipal(ISSUER.lower(), "Subject"),
        VerifiedPrincipal(ISSUER, "subject"),
        VerifiedPrincipal(ISSUER, " Subject "),
        VerifiedPrincipal("https://another.example", "Subject"),
    ],
)
def test_postgres_unknown_pair_never_provisions(resolution_connection, principal):
    seed_identity(resolution_connection)
    with pytest.raises(AccountNotProvisioned):
        resolve_on_connection(resolution_connection, principal)
    assert (
        resolution_connection.execute(
            select(func.count()).select_from(User)
        ).scalar_one()
        == 1
    )


@pytest.mark.parametrize("status", ["suspended", "archived"])
def test_postgres_inactive_account_is_not_reactivated(resolution_connection, status):
    user_id = seed_identity(resolution_connection, status=status)
    with pytest.raises(AccountUnavailable):
        resolve_on_connection(
            resolution_connection, VerifiedPrincipal(ISSUER, "Subject")
        )
    assert (
        resolution_connection.execute(
            select(User.status).where(User.id == user_id)
        ).scalar_one()
        == status
    )


def test_postgres_shared_email_and_subject_across_issuers_do_not_merge(
    resolution_connection,
):
    first = seed_identity(resolution_connection)
    second_issuer = "https://another.example"
    second = seed_identity(resolution_connection, issuer=second_issuer)
    assert first != second
    assert (
        resolve_on_connection(
            resolution_connection, VerifiedPrincipal(ISSUER, "Subject")
        ).user_id
        == first
    )
    assert (
        resolve_on_connection(
            resolution_connection, VerifiedPrincipal(second_issuer, "Subject")
        ).user_id
        == second
    )


def test_runtime_read_privilege_contract(resolution_engines):
    """Expect closed access unless exact-target read grants are separately approved.

    With approval, the empty lookup proves the projection can execute as runtime;
    it does not prove runtime success against populated mapping rows.
    """
    target = resolution_engines[1].url.database
    approved = os.environ.get("PIPESENTINEL_TEST_IDENTITY_READ_APPROVED") == target
    provisioning_approved = (
        target == "pipesentinel_test"
        and os.environ.get("PIPESENTINEL_TEST_PROVISIONING_APPROVED") == target
    )
    if provisioning_approved:
        assert approved, (
            "Provisioning test approval also requires the identity-read gate"
        )
    with resolution_engines[1].connect() as connection:
        for table, columns in (
            ("user_identities", ("issuer", "subject", "user_id")),
            ("users", ("id", "status")),
        ):
            for column in columns:
                assert (
                    connection.execute(
                        text(
                            "SELECT has_column_privilege("
                            "current_user, :table, :column, 'SELECT')"
                        ),
                        {"table": f"app.{table}", "column": column},
                    ).scalar_one()
                    == approved
                )
    with Session(bind=resolution_engines[1], autoflush=False) as session:
        expected = AccountNotProvisioned if approved else IdentityResolutionUnavailable
        with pytest.raises(expected):
            resolve_account(session, VerifiedPrincipal(ISSUER, str(uuid4())))
        assert not session.in_transaction()
    allowed_columns = (
        {
            ("user_identities", "issuer"),
            ("user_identities", "subject"),
            ("user_identities", "user_id"),
            ("users", "id"),
            ("users", "status"),
        }
        if approved
        else set()
    )
    allowed_insert_columns = (
        {
            ("users", "display_name"),
            ("user_identities", "user_id"),
            ("user_identities", "issuer"),
            ("user_identities", "subject"),
        }
        if provisioning_approved
        else set()
    )
    with resolution_engines[1].connect() as connection:
        for table in Base.metadata.sorted_tables:
            for action in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE"):
                assert not connection.execute(
                    text("SELECT has_table_privilege(current_user, :table, :action)"),
                    {"table": f"app.{table.name}", "action": action},
                ).scalar_one()
            for column in table.columns:
                for action in ("SELECT", "INSERT", "UPDATE", "REFERENCES"):
                    expected = (
                        action == "SELECT"
                        and (
                            table.name,
                            column.name,
                        )
                        in allowed_columns
                    ) or (
                        action == "INSERT"
                        and (table.name, column.name) in allowed_insert_columns
                    )
                    assert (
                        connection.execute(
                            text(
                                "SELECT has_column_privilege("
                                "current_user, :table, :column, :action)"
                            ),
                            {
                                "table": f"app.{table.name}",
                                "column": column.name,
                                "action": action,
                            },
                        ).scalar_one()
                        == expected
                    )
    # Actual rejected statements supplement catalog ACL checks. Every attempt has
    # its own transaction, rolled back even if an unexpected privilege lets it run.
    for statement in (
        "SELECT email FROM app.users",
        "SELECT id FROM app.user_identities",
        "SELECT id FROM app.organizations",
        "SELECT secret_verifier FROM app.producer_credentials",
        "SELECT version_num FROM app.alembic_version",
        (
            "INSERT INTO app.users (display_name,status) VALUES ('Denied synthetic user','active')"
            if provisioning_approved
            else "INSERT INTO app.users (display_name) VALUES ('Denied synthetic user')"
        ),
        (
            "INSERT INTO app.users (display_name,email) "
            "VALUES ('Denied synthetic user','denied@example.invalid')"
        ),
        (
            "INSERT INTO app.users (id,display_name) "
            "VALUES ('00000000-0000-0000-0000-000000000001','Denied synthetic user')"
        ),
        (
            "INSERT INTO app.user_identities (id,user_id,issuer,subject) VALUES "
            "('00000000-0000-0000-0000-000000000001',"
            "'00000000-0000-0000-0000-000000000001','https://denied.example','denied')"
        ),
        "INSERT INTO app.organizations (name,slug) VALUES ('Denied synthetic org','denied-org')",
        "UPDATE app.users SET status='suspended' WHERE false",
        (
            "UPDATE app.user_identities SET user_id="
            "'00000000-0000-0000-0000-000000000001' WHERE false"
        ),
        "DELETE FROM app.users WHERE false",
        "DELETE FROM app.user_identities WHERE false",
    ):
        with resolution_engines[1].connect() as connection:
            with pytest.raises(DBAPIError) as failure:
                connection.execute(text(statement))
            assert failure.value.orig.sqlstate == "42501"
