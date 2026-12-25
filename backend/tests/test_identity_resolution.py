"""Resolution policy tests; SQL execution/privileges require PostgreSQL separately."""

from dataclasses import FrozenInstanceError
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import (
    AccountNotProvisioned,
    AccountUnavailable,
    IdentityResolutionUnavailable,
    InvalidIdentityState,
)
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.repository import IdentityAccountRecord, IdentityRepository
from pipesentinel.identity.services import resolve_account

PRINCIPAL = VerifiedPrincipal("https://issuer.example/Realm", "Subject-1")


@pytest.fixture
def session():
    current = MagicMock(spec=Session)
    current.in_transaction.return_value = False
    current.new = set()
    current.dirty = set()
    current.deleted = set()
    return current


@pytest.mark.parametrize("subject", ["Subject-1", "s" * 255, " Subject-1 "])
def test_active_resolution_is_immutable_and_passes_exact_identity(session, subject):
    user_id = uuid4()
    principal = VerifiedPrincipal(PRINCIPAL.issuer, subject)
    with patch.object(
        IdentityRepository,
        "find_account",
        return_value=IdentityAccountRecord(user_id, user_id, "active"),
    ) as lookup:
        account = resolve_account(session, principal)
    assert account.user_id == user_id
    with pytest.raises(FrozenInstanceError):
        account.user_id = uuid4()
    lookup.assert_called_once_with(principal.issuer, principal.subject)
    session.begin.assert_called_once_with()
    session.commit.assert_not_called()
    session.add.assert_not_called()
    session.flush.assert_not_called()


def test_unknown_identity_does_not_provision(session):
    with (
        patch.object(IdentityRepository, "find_account", return_value=None),
        pytest.raises(AccountNotProvisioned, match="^account_not_provisioned$"),
    ):
        resolve_account(session, PRINCIPAL)
    session.add.assert_not_called()
    session.flush.assert_not_called()


@pytest.mark.parametrize("status", ["suspended", "archived"])
def test_inactive_account_is_rejected(session, status):
    user_id = uuid4()
    with (
        patch.object(
            IdentityRepository,
            "find_account",
            return_value=IdentityAccountRecord(user_id, user_id, status),
        ),
        pytest.raises(AccountUnavailable, match="^account_unavailable$"),
    ):
        resolve_account(session, PRINCIPAL)
    session.add.assert_not_called()


@pytest.mark.parametrize(
    "record",
    [
        IdentityAccountRecord(uuid4(), None, None),
        IdentityAccountRecord(uuid4(), uuid4(), "active"),
        IdentityAccountRecord(uuid4(), None, "active"),
        IdentityAccountRecord("not-a-uuid", "not-a-uuid", "active"),
        *[
            IdentityAccountRecord(user_id, user_id, status)
            for status in [None, "", "ACTIVE", "deleted"]
            for user_id in [uuid4()]
        ],
    ],
)
def test_invalid_mapping_fails_closed(session, record):
    with (
        patch.object(IdentityRepository, "find_account", return_value=record),
        pytest.raises(InvalidIdentityState, match="^invalid_identity_state$"),
    ):
        resolve_account(session, PRINCIPAL)


@pytest.mark.parametrize(
    "principal",
    [
        None,
        {"issuer": PRINCIPAL.issuer, "subject": PRINCIPAL.subject},
        VerifiedPrincipal("", "subject"),
        VerifiedPrincipal(" \t", "subject"),
        VerifiedPrincipal("https://issuer.example/\n", "subject"),
        VerifiedPrincipal(None, "subject"),
        VerifiedPrincipal(PRINCIPAL.issuer, None),
        *[
            VerifiedPrincipal(PRINCIPAL.issuer, subject)
            for subject in ["", "   ", "s" * 256, "é", "s\x00", "s\n", "s\x7f"]
        ],
    ],
)
def test_invalid_principal_never_queries(session, principal):
    with (
        patch.object(IdentityRepository, "find_account") as lookup,
        pytest.raises(InvalidIdentityState),
    ):
        resolve_account(session, principal)
    lookup.assert_not_called()
    session.begin.assert_not_called()


@pytest.mark.parametrize("attribute", ["new", "dirty", "deleted", "transaction"])
def test_resolution_refuses_to_commit_caller_work(session, attribute):
    if attribute == "transaction":
        session.in_transaction.return_value = True
    else:
        setattr(session, attribute, {object()})
    with pytest.raises(InvalidIdentityState):
        resolve_account(session, PRINCIPAL)
    session.begin.assert_not_called()
    session.commit.assert_not_called()
    session.rollback.assert_not_called()


def test_database_failure_is_sanitized_and_exits_transaction(session):
    error = OperationalError("private SQL", {}, Exception("private connection data"))
    with (
        patch.object(IdentityRepository, "find_account", side_effect=error),
        pytest.raises(IdentityResolutionUnavailable) as caught,
    ):
        resolve_account(session, PRINCIPAL)
    assert str(caught.value) == "identity_resolution_unavailable"
    assert caught.value.__suppress_context__
    assert session.begin.return_value.__exit__.call_args.args[0] is OperationalError


def test_query_projects_only_required_columns_and_binds_exact_pair(session):
    user_id = uuid4()
    session.execute.return_value.all.return_value = [(user_id, user_id, "active")]
    assert IdentityRepository(session).find_account(
        PRINCIPAL.issuer, PRINCIPAL.subject
    ) == IdentityAccountRecord(user_id, user_id, "active")
    statement = session.execute.call_args.args[0]
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert [column.key for column in statement.selected_columns] == [
        "user_id",
        "id",
        "status",
    ]
    assert "LEFT OUTER JOIN app.users" in sql
    assert "email" not in sql
    assert "lower(" not in sql
    assert PRINCIPAL.subject not in sql
    assert statement.compile().params["issuer_1"] == PRINCIPAL.issuer
    assert statement.compile().params["subject_1"] == PRINCIPAL.subject
    session.flush.assert_not_called()


@pytest.mark.parametrize("rows", [[], [(uuid4(), None, None)], [(1, 1, "active")] * 2])
def test_repository_unknown_or_broken_mapping_detection(session, rows):
    session.execute.return_value.all.return_value = rows
    repository = IdentityRepository(session)
    if len(rows) > 1:
        with pytest.raises(InvalidIdentityState):
            repository.find_account(PRINCIPAL.issuer, PRINCIPAL.subject)
    elif rows:
        assert (
            repository.find_account(PRINCIPAL.issuer, PRINCIPAL.subject).user_id is None
        )
    else:
        assert repository.find_account(PRINCIPAL.issuer, PRINCIPAL.subject) is None
