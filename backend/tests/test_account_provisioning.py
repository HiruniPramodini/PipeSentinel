"""Provisioning admission, transactions and failures; no live database changes."""

from dataclasses import FrozenInstanceError
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session
from sqlalchemy.orm.session import SessionTransaction

from pipesentinel.identity.errors import (
    AccountProvisioningUnavailable,
    AccountUnavailable,
    InvalidAccountProfile,
    InvalidIdentityState,
    ProvisioningDenied,
)
from pipesentinel.identity.models import User
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.provisioning_policy import ProvisioningPolicy
from pipesentinel.identity.repository import IdentityAccountRecord, IdentityRepository
from pipesentinel.identity.services import provision_account

PRINCIPAL = VerifiedPrincipal("https://admission.example/Realm", "Human-1")
POLICY = ProvisioningPolicy(frozenset({PRINCIPAL}))


class DatabaseDiagnosticError(Exception):
    def __init__(
        self,
        code="23505",
        constraint="uq_user_identities_issuer_subject",
        schema="app",
        table="user_identities",
    ):
        super().__init__("private database diagnostic")
        self.sqlstate = code
        self.diag = SimpleNamespace(
            constraint_name=constraint, schema_name=schema, table_name=table
        )


def duplicate_error(**diagnostics):
    return IntegrityError("private SQL", {}, DatabaseDiagnosticError(**diagnostics))


@pytest.fixture
def repository():
    with patch(
        "pipesentinel.identity.services.IdentityRepository", autospec=True
    ) as cls:
        current = cls.return_value
        current.find_account.return_value = None
        current.create_user.return_value = uuid4()
        yield current


@pytest.mark.parametrize("policy", [None, ProvisioningPolicy(), object()])
def test_provisioning_is_default_deny_before_database_access(policy, repository):
    with Session() as session, pytest.raises(ProvisioningDenied):
        provision_account(session, PRINCIPAL, "Name", policy=policy)
    repository.find_account.assert_not_called()
    repository.create_user.assert_not_called()


@pytest.mark.parametrize(
    "principal",
    [
        VerifiedPrincipal(PRINCIPAL.issuer.lower(), PRINCIPAL.subject),
        VerifiedPrincipal(PRINCIPAL.issuer, PRINCIPAL.subject.lower()),
        VerifiedPrincipal("https://another.example", PRINCIPAL.subject),
        VerifiedPrincipal(PRINCIPAL.issuer, "Another-human"),
    ],
)
def test_admission_requires_exact_server_approved_pair(repository, principal):
    with Session() as session, pytest.raises(ProvisioningDenied):
        provision_account(session, principal, "Name", policy=POLICY)
    repository.find_account.assert_not_called()


def test_policy_is_immutable_and_rejects_mutable_configuration():
    with pytest.raises(FrozenInstanceError):
        POLICY.allowed_identities = frozenset()
    with pytest.raises(ProvisioningDenied):
        ProvisioningPolicy({PRINCIPAL})
    with pytest.raises(InvalidIdentityState):
        ProvisioningPolicy(frozenset({VerifiedPrincipal("", "subject")}))


def test_atomic_new_account_returns_only_after_transaction_exit(repository):
    with Session() as session:
        result = provision_account(session, PRINCIPAL, "  Human Name  ", policy=POLICY)
        assert not session.in_transaction()
    assert result.user_id == repository.create_user.return_value
    assert result.created
    repository.find_account.assert_called_once_with(PRINCIPAL.issuer, PRINCIPAL.subject)
    repository.create_user.assert_called_once_with("Human Name")
    repository.insert_identity.assert_called_once_with(
        result.user_id, PRINCIPAL.issuer, PRINCIPAL.subject
    )
    with pytest.raises(FrozenInstanceError):
        result.created = False


def test_existing_account_retry_does_not_overwrite_profile_or_create_another(
    repository,
):
    user_id = uuid4()
    repository.find_account.return_value = IdentityAccountRecord(
        user_id, user_id, "active"
    )
    with Session() as session:
        result = provision_account(
            session, PRINCIPAL, "Ignored new name", policy=POLICY
        )
        assert not session.in_transaction()
    assert result.user_id == user_id and not result.created
    repository.create_user.assert_not_called()
    repository.insert_identity.assert_not_called()


@pytest.mark.parametrize("status", ["suspended", "archived"])
def test_inactive_account_never_reactivated(repository, status):
    user_id = uuid4()
    repository.find_account.return_value = IdentityAccountRecord(
        user_id, user_id, status
    )
    with Session() as session:
        with pytest.raises(AccountUnavailable):
            provision_account(session, PRINCIPAL, "Name", policy=POLICY)
        assert not session.in_transaction()
    repository.create_user.assert_not_called()
    repository.insert_identity.assert_not_called()


@pytest.mark.parametrize("status", [None, "unexpected"])
def test_invalid_stored_status_fails_closed(repository, status):
    user_id = uuid4()
    repository.find_account.return_value = IdentityAccountRecord(
        user_id, user_id, status
    )
    with Session() as session, pytest.raises(InvalidIdentityState):
        provision_account(session, PRINCIPAL, "Name", policy=POLICY)
    repository.create_user.assert_not_called()


def test_dangling_mapping_is_not_replaced(repository):
    repository.find_account.return_value = IdentityAccountRecord(uuid4(), None, None)
    with Session() as session, pytest.raises(InvalidIdentityState):
        provision_account(session, PRINCIPAL, "Name", policy=POLICY)
    repository.create_user.assert_not_called()


@pytest.mark.parametrize(
    "name", [None, 7, "", "   ", "x" * 151, "Name\n", "\tName", "N\x00", "N\u200b"]
)
def test_invalid_profile_rejected_before_database_access(repository, name):
    with Session() as session, pytest.raises(InvalidAccountProfile):
        provision_account(session, PRINCIPAL, name, policy=POLICY)
    repository.find_account.assert_not_called()


@pytest.mark.parametrize(
    "principal", [None, {"issuer": PRINCIPAL.issuer}, VerifiedPrincipal("", "subject")]
)
def test_unverified_or_invalid_identity_never_reaches_repository(repository, principal):
    with Session() as session, pytest.raises(InvalidIdentityState):
        provision_account(session, principal, "Name", policy=POLICY)
    repository.find_account.assert_not_called()


def test_caller_pending_work_is_never_committed_or_rolled_back(repository):
    with Session() as session:
        pending = User(display_name="Caller-owned")
        session.add(pending)
        with pytest.raises(InvalidIdentityState):
            provision_account(session, PRINCIPAL, "Name", policy=POLICY)
        assert pending in session.new and session.in_transaction()
    repository.find_account.assert_not_called()


def test_duplicate_loser_rolls_back_before_new_transaction_resolves_winner(repository):
    winner_id = uuid4()
    repository.find_account.side_effect = [
        None,
        IdentityAccountRecord(winner_id, winner_id, "active"),
    ]
    repository.insert_identity.side_effect = duplicate_error()
    transactions = []
    with Session() as session:

        def lookup(*_args):
            transactions.append(session.get_transaction())
            if len(transactions) == 1:
                return None
            assert transactions[0] is not transactions[1]
            assert not transactions[0].is_active
            return IdentityAccountRecord(winner_id, winner_id, "active")

        repository.find_account.side_effect = lookup
        result = provision_account(session, PRINCIPAL, "Name", policy=POLICY)
        assert not session.in_transaction()
    assert result.user_id == winner_id and not result.created
    repository.create_user.assert_called_once()


def test_winner_suspension_is_rechecked_after_unique_conflict(repository):
    winner = uuid4()
    repository.find_account.side_effect = [
        None,
        IdentityAccountRecord(winner, winner, "suspended"),
    ]
    repository.insert_identity.side_effect = duplicate_error()
    with Session() as session, pytest.raises(AccountUnavailable):
        provision_account(session, PRINCIPAL, "Name", policy=POLICY)


def test_retry_can_create_if_mapping_is_still_absent(repository):
    repository.insert_identity.side_effect = [duplicate_error(), None]
    with Session() as session:
        result = provision_account(session, PRINCIPAL, "Name", policy=POLICY)
        assert not session.in_transaction()
    assert result.created
    assert repository.create_user.call_count == 2


def test_contention_retry_is_bounded(repository):
    repository.insert_identity.side_effect = duplicate_error()
    with Session() as session:
        with pytest.raises(AccountProvisioningUnavailable) as failure:
            provision_account(session, PRINCIPAL, "Name", policy=POLICY)
        assert not session.in_transaction()
    assert str(failure.value) == "account_provisioning_unavailable"
    assert repository.create_user.call_count == 3


@pytest.mark.parametrize(
    "diagnostics",
    [
        {"code": "23503"},
        {"constraint": "pk_users"},
        {"schema": "other"},
        {"table": "other"},
        {"constraint": None},
    ],
)
def test_other_integrity_errors_are_not_duplicate_identity_retries(
    repository, diagnostics
):
    repository.insert_identity.side_effect = duplicate_error(**diagnostics)
    with Session() as session:
        with pytest.raises(AccountProvisioningUnavailable) as failure:
            provision_account(session, PRINCIPAL, "Name", policy=POLICY)
        assert not session.in_transaction()
    assert repository.create_user.call_count == 1
    assert failure.value.__suppress_context__


@pytest.mark.parametrize("method", ["find_account", "create_user", "insert_identity"])
def test_database_errors_are_sanitized_and_transaction_is_reusable(repository, method):
    getattr(repository, method).side_effect = OperationalError(
        "private SQL", {}, Exception("private credentials")
    )
    with Session() as session:
        with pytest.raises(AccountProvisioningUnavailable) as failure:
            provision_account(session, PRINCIPAL, "Name", policy=POLICY)
        assert str(failure.value) == "account_provisioning_unavailable"
        assert failure.value.__suppress_context__
        assert not session.in_transaction()
        with session.begin():
            pass


def test_commit_failure_never_reports_success_and_later_retry_can_find_result(
    repository,
):
    error = OperationalError("commit", {}, Exception("private connection detail"))
    with Session() as session:
        with (
            patch.object(SessionTransaction, "commit", side_effect=error),
            pytest.raises(AccountProvisioningUnavailable),
        ):
            provision_account(session, PRINCIPAL, "Name", policy=POLICY)
        assert not session.in_transaction()
        user_id = repository.create_user.return_value
        repository.find_account.return_value = IdentityAccountRecord(
            user_id, user_id, "active"
        )
        result = provision_account(session, PRINCIPAL, "Name", policy=POLICY)
    assert result.user_id == user_id and not result.created


def test_repository_insert_projection_matches_minimum_privileges():
    session = MagicMock(spec=Session)
    user_id = uuid4()
    session.execute.return_value.scalar_one.return_value = user_id
    repository = IdentityRepository(session)
    assert repository.create_user("Name") == user_id
    repository.insert_identity(user_id, PRINCIPAL.issuer, PRINCIPAL.subject)
    user_statement, identity_statement = [
        call.args[0] for call in session.execute.call_args_list
    ]
    user_sql = str(user_statement.compile(dialect=postgresql.dialect()))
    identity_sql = str(identity_statement.compile(dialect=postgresql.dialect()))
    assert "RETURNING app.users.id" in user_sql
    assert (
        "display_name" in user_sql
        and "status" not in user_sql
        and "email" not in user_sql
    )
    assert "RETURNING" not in identity_sql
    assert set(user_statement.compile().params) == {"display_name"}
    assert set(identity_statement.compile().params) == {"user_id", "issuer", "subject"}
    session.commit.assert_not_called()
    session.flush.assert_not_called()


def test_repository_rejects_invalid_returned_user_id():
    session = MagicMock(spec=Session)
    session.execute.return_value.scalar_one.return_value = None
    with pytest.raises(InvalidIdentityState):
        IdentityRepository(session).create_user("Name")
