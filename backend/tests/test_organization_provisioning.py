"""Organization policy, ownership, retries and schema/SQL contracts, without a DB."""

import warnings
from dataclasses import FrozenInstanceError
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import (
    AccountNotProvisioned,
    AccountUnavailable,
    InvalidIdentityState,
    InvalidOrganizationRequest,
    OrganizationConflict,
    OrganizationIdempotencyConflict,
    OrganizationProvisioningDenied,
    OrganizationProvisioningUnavailable,
    OrganizationUnavailable,
)
from pipesentinel.identity.organization_policy import OrganizationProvisioningPolicy
from pipesentinel.identity.organization_repository import (
    OrganizationRepository,
    OrganizationRequestRecord,
)
from pipesentinel.identity.organization_schemas import OrganizationProvisionRequest
from pipesentinel.identity.organization_services import provision_organization
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.repository import IdentityAccountRecord

ACTOR = uuid4()
PRINCIPAL = VerifiedPrincipal("https://organization.example", "human")
POLICY = OrganizationProvisioningPolicy(frozenset({ACTOR}))
COMMAND = OrganizationProvisionRequest(
    request_key=uuid4(), name="Example", slug="example"
)


def conflict(
    table="organizations",
    constraint="uq_organizations_slug",
    code="23505",
    schema="app",
):
    original = Exception("private database detail")
    original.sqlstate = code
    original.diag = SimpleNamespace(
        table_name=table, constraint_name=constraint, schema_name=schema
    )
    return IntegrityError("private SQL", {}, original)


@pytest.fixture
def repositories():
    with (
        patch(
            "pipesentinel.identity.organization_services.IdentityRepository",
            autospec=True,
        ) as identities,
        patch(
            "pipesentinel.identity.organization_services.OrganizationRepository",
            autospec=True,
        ) as organizations,
    ):
        identities.return_value.find_account.return_value = IdentityAccountRecord(
            ACTOR, ACTOR, "active"
        )
        repository = organizations.return_value
        repository.lock_actor.return_value = IdentityAccountRecord(
            ACTOR, ACTOR, "active"
        )
        repository.find_request.return_value = None
        repository.create_organization.return_value = uuid4()
        repository.create_initial_owner.return_value = uuid4()
        yield identities.return_value, repository


def receipt(**changes):
    values = {
        "name": COMMAND.name,
        "slug": COMMAND.slug,
        "organization_id": uuid4(),
        "organization_status": "active",
        "membership_id": uuid4(),
        "member_user_id": ACTOR,
        "membership_role": "owner",
        "membership_status": "active",
    }
    values.update(changes)
    return OrganizationRequestRecord(**values)


@pytest.mark.parametrize("policy", [None, OrganizationProvisioningPolicy(), object()])
def test_default_deny_before_query(repositories, policy):
    with Session() as session, pytest.raises(OrganizationProvisioningDenied):
        provision_organization(session, PRINCIPAL, COMMAND, policy=policy)
    repositories[0].find_account.assert_not_called()


def test_policy_must_be_immutable_server_configuration():
    with pytest.raises(OrganizationProvisioningDenied):
        OrganizationProvisioningPolicy({ACTOR})
    with pytest.raises(OrganizationProvisioningDenied):
        OrganizationProvisioningPolicy(frozenset({"client-id"}))
    with pytest.raises(FrozenInstanceError):
        POLICY.allowed_user_ids = frozenset()


def test_success_derives_owner_and_records_all_in_one_transaction(repositories):
    identities, repository = repositories
    with Session() as session:
        result = provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
        assert not session.in_transaction()
    assert result.created and result.owner_user_id == ACTOR
    identities.find_account.assert_called_once_with(PRINCIPAL.issuer, PRINCIPAL.subject)
    repository.lock_actor.assert_called_once_with(ACTOR)
    repository.create_initial_owner.assert_called_once_with(
        result.organization_id, ACTOR
    )
    repository.record_request.assert_called_once_with(
        ACTOR, result.organization_id, COMMAND
    )
    with pytest.raises(FrozenInstanceError):
        result.owner_user_id = uuid4()


@pytest.mark.parametrize(
    "where,status",
    [
        ("lookup", "suspended"),
        ("lookup", "archived"),
        ("lock", "suspended"),
        ("lock", "archived"),
    ],
)
def test_inactive_account_and_racing_suspension_deny(repositories, where, status):
    identities, repository = repositories
    record = IdentityAccountRecord(ACTOR, ACTOR, status)
    if where == "lookup":
        identities.find_account.return_value = record
    else:
        repository.lock_actor.return_value = record
    with Session() as session, pytest.raises(AccountUnavailable):
        provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    repository.create_organization.assert_not_called()


def test_unknown_identity_cannot_create_internal_account_or_organization(repositories):
    repositories[0].find_account.return_value = None
    with Session() as session, pytest.raises(AccountNotProvisioned):
        provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    repositories[1].create_organization.assert_not_called()


def test_other_resolved_user_does_not_inherit_policy_admission(repositories):
    other = uuid4()
    repositories[0].find_account.return_value = IdentityAccountRecord(
        other, other, "active"
    )
    with Session() as session, pytest.raises(OrganizationProvisioningDenied):
        provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    repositories[1].lock_actor.assert_not_called()


def test_identical_retry_returns_same_ids_without_inserts(repositories):
    existing = receipt()
    repository = repositories[1]
    repository.find_request.return_value = existing
    with Session() as session:
        result = provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    assert result.organization_id == existing.organization_id and not result.created
    repository.find_request.assert_called_once_with(ACTOR, COMMAND.request_key)
    repository.create_organization.assert_not_called()
    repository.record_request.assert_not_called()


@pytest.mark.parametrize("changes", [{"name": "Changed"}, {"slug": "changed"}])
def test_payload_conflict_is_actor_scoped_and_has_no_effect(repositories, changes):
    repositories[1].find_request.return_value = receipt(**changes)
    with Session() as session, pytest.raises(OrganizationIdempotencyConflict):
        provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    repositories[1].create_organization.assert_not_called()


@pytest.mark.parametrize(
    "changes",
    [
        {"organization_status": "suspended"},
        {"organization_status": None},
        {"membership_id": None},
        {"member_user_id": uuid4()},
        {"membership_role": "admin"},
        {"membership_status": "revoked"},
    ],
)
def test_inactive_or_corrupt_replay_is_not_recreated(repositories, changes):
    repositories[1].find_request.return_value = receipt(**changes)
    with Session() as session, pytest.raises(OrganizationUnavailable):
        provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    repositories[1].create_organization.assert_not_called()


@pytest.mark.parametrize("constraint", ["uq_organizations_slug", "pk_organizations"])
def test_duplicate_slug_or_generated_id_rolls_back(repositories, constraint):
    repository = repositories[1]
    repository.create_organization.side_effect = conflict(constraint=constraint)
    with Session() as session:
        with pytest.raises(OrganizationConflict) as failure:
            provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
        assert not session.in_transaction()
    assert str(failure.value) == "organization_conflict"
    repository.create_initial_owner.assert_not_called()


@pytest.mark.parametrize(
    "method",
    [
        "lock_actor",
        "find_request",
        "create_organization",
        "create_initial_owner",
        "record_request",
    ],
)
def test_sql_failure_exits_whole_transaction_safely(repositories, method):
    getattr(repositories[1], method).side_effect = OperationalError(
        "private SQL", {}, Exception("private password")
    )
    with Session() as session:
        with pytest.raises(OrganizationProvisioningUnavailable) as failure:
            provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
        assert not session.in_transaction()
        assert str(failure.value) == "organization_provisioning_unavailable"
        assert failure.value.__suppress_context__
        with session.begin():
            pass


def test_exact_receipt_race_rolls_back_then_recovers_winner(repositories):
    repository = repositories[1]
    existing = receipt()
    repository.find_request.side_effect = [None, existing]
    repository.record_request.side_effect = conflict(
        "organization_provisioning_requests", "uq_org_provisioning_actor_key"
    )
    with Session() as session:
        result = provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
        assert not session.in_transaction()
    assert not result.created and result.organization_id == existing.organization_id
    assert repository.lock_actor.call_count == 2


def test_receipt_contention_is_bounded(repositories):
    repositories[1].record_request.side_effect = conflict(
        "organization_provisioning_requests", "uq_org_provisioning_actor_key"
    )
    with Session() as session, pytest.raises(OrganizationProvisioningUnavailable):
        provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    assert repositories[1].create_organization.call_count == 3


@pytest.mark.parametrize(
    "kwargs",
    [
        {"code": "23503"},
        {"schema": "other"},
        {"constraint": "other"},
        {"table": "other"},
    ],
)
def test_unrelated_integrity_errors_do_not_retry(repositories, kwargs):
    repositories[1].record_request.side_effect = conflict(**kwargs)
    with Session() as session, pytest.raises(OrganizationProvisioningUnavailable):
        provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    assert repositories[1].create_organization.call_count == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", " "),
        ("name", "x" * 151),
        ("name", "Name\n"),
        ("name", 7),
        ("slug", "Bad-Slug"),
        ("slug", "has space"),
        ("slug", "a--b"),
        ("slug", "a\n"),
        ("slug", "a" * 101),
        ("request_key", UUID(int=0)),
        ("request_key", "not-uuid"),
        ("owner_user_id", uuid4()),
        ("user_id", uuid4()),
        ("organization_id", uuid4()),
        ("role", "owner"),
        ("status", "active"),
    ],
)
def test_request_rejects_invalid_data_and_ownership_fields(field, value):
    values = COMMAND.model_dump()
    values[field] = value
    with pytest.raises(ValidationError):
        OrganizationProvisionRequest.model_validate(values)


def test_name_is_canonical_but_slug_is_not_silently_rewritten():
    values = COMMAND.model_dump()
    values["name"] = "  Example  "
    assert OrganizationProvisionRequest.model_validate(values).name == "Example"


def test_construct_bypass_is_revalidated(repositories):
    request = OrganizationProvisionRequest.model_construct(
        request_key=COMMAND.request_key, name="Example", slug="UPPER"
    )
    with Session() as session, pytest.raises(InvalidOrganizationRequest):
        provision_organization(session, PRINCIPAL, request, policy=POLICY)
    repositories[0].find_account.assert_not_called()


def test_raw_account_id_cannot_replace_verified_identity(repositories):
    with Session() as session, pytest.raises(InvalidIdentityState):
        provision_organization(session, ACTOR, COMMAND, policy=POLICY)
    repositories[0].find_account.assert_not_called()


def test_existing_transaction_is_not_committed(repositories):
    with Session() as session, session.begin():
        with pytest.raises(InvalidIdentityState):
            provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
        assert session.in_transaction()
    repositories[0].find_account.assert_not_called()


def test_repository_sql_keeps_owner_and_defaults_out_of_client_control():
    session = MagicMock(spec=Session)
    session.execute.return_value.scalar_one.return_value = uuid4()
    repository = OrganizationRepository(session)
    org_id = repository.create_organization(COMMAND)
    repository.create_initial_owner(org_id, ACTOR)
    repository.record_request(ACTOR, org_id, COMMAND)
    statements = [call.args[0] for call in session.execute.call_args_list]
    assert set(statements[0].compile().params) == {"name", "slug"}
    assert statements[1].compile().params["role"] == "owner"
    assert statements[1].compile().params["user_id"] == ACTOR
    assert "RETURNING" not in str(statements[2].compile(dialect=postgresql.dialect()))
    session.commit.assert_not_called()


def test_lock_must_revalidate_the_same_resolved_user(repositories):
    other = uuid4()
    repositories[1].lock_actor.return_value = IdentityAccountRecord(
        other, other, "active"
    )
    with Session() as session, pytest.raises(InvalidIdentityState):
        provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
    repositories[1].create_organization.assert_not_called()


def test_request_projection_is_actor_scoped_and_lock_sql_is_explicit():
    session = MagicMock(spec=Session)
    session.execute.return_value.one_or_none.return_value = None
    repository = OrganizationRepository(session)
    repository.lock_actor(ACTOR)
    repository.find_request(ACTOR, COMMAND.request_key)
    lock, lookup = [call.args[0] for call in session.execute.call_args_list]
    assert str(lock) == "SELECT id, status FROM app.lock_provisioning_actor(:actor_id)"
    assert session.execute.call_args_list[0].args[1] == {"actor_id": ACTOR}
    assert lookup.compile().params["creator_user_id_1"] == ACTOR
    assert lookup.compile().params["request_key_1"] == COMMAND.request_key
    assert "contact_email" not in str(lookup)


def test_commit_failure_does_not_report_created_organization(repositories):
    from sqlalchemy.orm.session import SessionTransaction

    error = OperationalError("commit", {}, Exception("private detail"))
    with Session() as session:
        with (
            patch.object(SessionTransaction, "commit", side_effect=error),
            pytest.raises(OrganizationProvisioningUnavailable),
        ):
            provision_organization(session, PRINCIPAL, COMMAND, policy=POLICY)
        assert not session.in_transaction()


@pytest.mark.parametrize("field", ["name", "slug"])
def test_forged_types_are_rejected_without_logging_input_warnings(repositories, field):
    values = COMMAND.model_dump()
    values[field] = 123
    request = OrganizationProvisionRequest.model_construct(**values)
    with (
        warnings.catch_warnings(record=True) as captured,
        Session() as session,
        pytest.raises(InvalidOrganizationRequest),
    ):
        provision_organization(session, PRINCIPAL, request, policy=POLICY)
    assert not captured
    repositories[0].find_account.assert_not_called()
