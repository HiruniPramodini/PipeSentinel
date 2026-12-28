"""Approved rule cells, invalid evidence and resolver-backed assessment boundary."""

import warnings
from dataclasses import FrozenInstanceError, replace
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import InvalidIdentityState
from pipesentinel.identity.organization_action_policy import _evaluate
from pipesentinel.identity.organization_action_repository import (
    OrganizationActionRepository,
)
from pipesentinel.identity.organization_action_services import (
    assess_organization_action,
)
from pipesentinel.identity.organization_actions import (
    MEMBERSHIP_TARGET_ACTIONS,
    OrganizationAssessmentUnavailable,
    _OrganizationEvidence,
)
from pipesentinel.identity.organization_actions import AssessmentDecision as D
from pipesentinel.identity.organization_actions import AssessmentReason as R
from pipesentinel.identity.organization_actions import OrganizationAction as A
from pipesentinel.identity.organization_actions import (
    OrganizationAssessmentRequest as Request,
)
from pipesentinel.identity.principal import VerifiedPrincipal

ACTOR, ORG, MEMBER, TARGET, TARGET_MEMBER = (uuid4() for _ in range(5))
PRINCIPAL = VerifiedPrincipal("https://actions.example", "human")


def command(action=A.METADATA_READ, **changes):
    values = {
        "action": action.value if isinstance(action, A) else str(action),
        "organization_id": ORG,
    }
    if action in MEMBERSHIP_TARGET_ACTIONS:
        values["target_membership_id"] = TARGET_MEMBER
    if action == A.MEMBER_ADD:
        values["target_user_id"] = TARGET
    if action == A.METADATA_UPDATE:
        values["changed_fields"] = frozenset({"name"})
    if action == A.SELF_ROLE_CHANGE:
        values["requested_role"] = "member"
    if action in {A.SELF_LEAVE, A.SELF_ROLE_CHANGE}:
        values["target_membership_id"] = MEMBER
    values.update(changes)
    return Request(**values)


def evidence(action=A.METADATA_READ, role="owner", **changes):
    values = {
        "mapped_user_id": ACTOR,
        "actor_user_id": ACTOR,
        "actor_status": "active",
        "organization_id": ORG,
        "organization_status": "active",
        "actor_membership_id": MEMBER,
        "actor_member_org_id": ORG,
        "actor_member_user_id": ACTOR,
        "actor_role": role,
        "actor_member_status": "active",
    }
    if action in MEMBERSHIP_TARGET_ACTIONS:
        values.update(
            target_membership_id=TARGET_MEMBER,
            target_org_id=ORG,
            target_member_user_id=TARGET,
            target_user_id=TARGET,
            target_role="member",
            target_member_status="active",
            target_user_status="active",
        )
    if action in {A.ADMIN_DEMOTE, A.ADMIN_REMOVE}:
        values["target_role"] = "admin"
    if action == A.OWNER_CHANGE:
        values["target_role"] = "owner"
    if action == A.MEMBER_ADD:
        values.update(target_user_id=TARGET, target_user_status="active")
    if action in {A.SELF_LEAVE, A.SELF_ROLE_CHANGE}:
        values.update(
            target_membership_id=MEMBER,
            target_member_user_id=ACTOR,
            target_user_id=ACTOR,
            target_role=role,
        )
    values.update(changes)
    return _OrganizationEvidence(**values)


# Each cell is a distinct approved role/action requirement, including deferred
# workflows and fail-closed workspace evidence (unavailable under existing grants).
ROLE_CELLS = {
    A.METADATA_READ: (D.ALLOW, D.ALLOW, D.ALLOW),
    A.METADATA_UPDATE: (D.ALLOW, D.ALLOW, D.DENY),
    A.DIRECTORY_READ: (D.ALLOW, D.ALLOW, D.ALLOW),
    A.MEMBER_ADD: (D.ALLOW, D.ALLOW, D.DENY),
    A.MEMBER_REMOVE: (D.ALLOW, D.ALLOW, D.DENY),
    A.ADMIN_PROMOTE: (D.ALLOW, D.DENY, D.DENY),
    A.ADMIN_DEMOTE: (D.ALLOW, D.DENY, D.DENY),
    A.ADMIN_REMOVE: (D.ALLOW, D.DENY, D.DENY),
    A.SELF_LEAVE: (D.DEFERRED, D.DEFERRED, D.DEFERRED),
    A.SELF_ROLE_CHANGE: (D.DEFERRED, D.DEFERRED, D.DEFERRED),
    A.OWNER_ADD: (D.DEFERRED, D.DENY, D.DENY),
    A.OWNER_CHANGE: (D.DEFERRED, D.DENY, D.DENY),
    A.OWNERSHIP_TRANSFER: (D.DEFERRED, D.DENY, D.DENY),
    A.ORGANIZATION_DELETE: (D.DEFERRED, D.DENY, D.DENY),
    A.MEMBERSHIP_LIFECYCLE: (D.DEFERRED, D.DEFERRED, D.DENY),
    A.ACCOUNT_STATUS: (D.DEFERRED, D.DEFERRED, D.DEFERRED),
    A.IDENTITY_LINK: (D.DEFERRED, D.DEFERRED, D.DEFERRED),
    A.WORKSPACE_CREATE: (D.DEFERRED, D.DEFERRED, D.DENY),
    A.WORKSPACE_GRANT_MANAGE: (D.DEFERRED, D.DEFERRED, D.DENY),
    A.WORKSPACE_SELF_GRANT: (D.DEFERRED, D.DEFERRED, D.DENY),
    A.PIPELINE_READ: (D.DENY, D.DENY, D.DENY),
    A.PIPELINE_MUTATE: (D.DENY, D.DENY, D.DENY),
    A.INCIDENT_READ: (D.DENY, D.DENY, D.DENY),
    A.INCIDENT_MUTATE: (D.DENY, D.DENY, D.DENY),
    A.PRODUCER_CREDENTIAL_MANAGE: (D.DEFERRED, D.DEFERRED, D.DENY),
    A.OBSERVATIONS_SUBMIT: (D.DENY, D.DENY, D.DENY),
}


@pytest.mark.parametrize(
    "action,role,expected",
    [
        (action, role, decision)
        for action, cells in ROLE_CELLS.items()
        for role, decision in zip(("owner", "admin", "member"), cells, strict=True)
    ],
)
def test_approved_role_action_cells(action, role, expected):
    result = _evaluate(command(action), action, evidence(action, role))
    assert result.decision == expected
    assert result.operation_available is False
    with pytest.raises(TypeError):
        bool(result)


def test_enum_has_no_untested_actions():
    assert set(ROLE_CELLS) == set(A)


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"mapped_user_id": uuid4()}, R.INVALID_EVIDENCE),
        ({"actor_user_id": None}, R.INVALID_EVIDENCE),
        ({"actor_status": "suspended"}, R.ACTOR_INACTIVE),
        ({"actor_status": "archived"}, R.ACTOR_INACTIVE),
        ({"actor_status": "unexpected"}, R.INVALID_EVIDENCE),
        ({"organization_id": None}, R.ORGANIZATION_MISSING),
        ({"organization_id": uuid4()}, R.INVALID_EVIDENCE),
        ({"organization_status": "suspended"}, R.ORGANIZATION_INACTIVE),
        ({"organization_status": "archived"}, R.ORGANIZATION_INACTIVE),
        ({"actor_membership_id": None}, R.MEMBERSHIP_MISSING),
        ({"actor_member_user_id": uuid4()}, R.INVALID_EVIDENCE),
        ({"actor_member_org_id": uuid4()}, R.INVALID_EVIDENCE),
        ({"actor_role": "superadmin"}, R.INVALID_EVIDENCE),
        ({"actor_member_status": "revoked"}, R.MEMBERSHIP_INACTIVE),
        ({"actor_member_status": "suspended"}, R.MEMBERSHIP_INACTIVE),
        ({"actor_member_status": "unexpected"}, R.INVALID_EVIDENCE),
    ],
)
def test_common_evidence_gates_override_owner(changes, reason):
    assert _evaluate(command(), A.METADATA_READ, evidence(**changes)).reason == reason


@pytest.mark.parametrize(
    "changes",
    [
        {"target_membership_id": None},
        {"target_org_id": uuid4()},
        {"target_member_user_id": uuid4()},
        {"target_user_id": None},
        {"target_role": "root"},
        {"target_member_status": "unknown"},
    ],
)
def test_target_evidence_binding(changes):
    assert (
        _evaluate(
            command(A.MEMBER_REMOVE),
            A.MEMBER_REMOVE,
            evidence(A.MEMBER_REMOVE, **changes),
        ).decision
        == D.DENY
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"target_member_status": "revoked"},
        {"target_member_status": "suspended"},
        {"target_user_status": "suspended"},
        {"target_user_status": "archived"},
    ],
)
def test_ordinary_target_must_be_active(changes):
    assert (
        _evaluate(
            command(A.MEMBER_REMOVE),
            A.MEMBER_REMOVE,
            evidence(A.MEMBER_REMOVE, **changes),
        ).reason
        == R.TARGET_INACTIVE
    )


@pytest.mark.parametrize(
    "action,target_role",
    [
        (A.MEMBER_REMOVE, "admin"),
        (A.MEMBER_REMOVE, "owner"),
        (A.ADMIN_PROMOTE, "admin"),
        (A.ADMIN_PROMOTE, "owner"),
        (A.ADMIN_DEMOTE, "owner"),
        (A.ADMIN_REMOVE, "owner"),
    ],
)
def test_action_cannot_relabel_protected_target(action, target_role):
    assert (
        _evaluate(
            command(action), action, evidence(action, target_role=target_role)
        ).decision
        == D.DENY
    )


@pytest.mark.parametrize(
    "actor_role,new_role",
    [("member", "admin"), ("member", "owner"), ("admin", "owner")],
)
def test_self_promotion_denied(actor_role, new_role):
    assert (
        _evaluate(
            command(A.SELF_ROLE_CHANGE, requested_role=new_role),
            A.SELF_ROLE_CHANGE,
            evidence(A.SELF_ROLE_CHANGE, actor_role),
        ).reason
        == R.SELF_ACTION_DENIED
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"candidate_membership_id": uuid4()},
        {"target_user_id": None},
        {"target_user_status": "suspended"},
        {"target_user_status": "archived"},
    ],
)
def test_member_add_cannot_enroll_inactive_or_existing_target(changes):
    assert (
        _evaluate(
            command(A.MEMBER_ADD), A.MEMBER_ADD, evidence(A.MEMBER_ADD, **changes)
        ).decision
        == D.DENY
    )


@pytest.mark.parametrize(
    "fields",
    [
        frozenset(),
        frozenset({"slug"}),
        frozenset({"name", "status"}),
        frozenset({"contact_email"}),
    ],
)
def test_name_only_whitelist(fields):
    assert (
        _evaluate(
            command(A.METADATA_UPDATE, changed_fields=fields),
            A.METADATA_UPDATE,
            evidence(),
        ).reason
        == R.PROTECTED_FIELDS
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"target_user_id": uuid4()},
        {"target_membership_id": uuid4()},
        {"requested_role": "owner"},
        {"changed_fields": frozenset({"name"})},
    ],
)
def test_read_action_rejects_mutation_and_target_smuggling(changes):
    with Session() as session:
        assert (
            assess_organization_action(session, PRINCIPAL, command(**changes)).decision
            == D.DENY
        )
        assert not session.in_transaction()


@pytest.mark.parametrize(
    "field",
    [
        "actor_role",
        "target_role",
        "status",
        "workspace_grant",
        "owner_count",
        "trusted_context",
    ],
)
def test_untrusted_evidence_fields_not_in_request_contract(field):
    with pytest.raises(ValidationError):
        Request.model_validate(
            {"action": A.METADATA_READ.value, "organization_id": ORG, field: "forged"}
        )


def test_contract_rejects_nil_and_fake_types():
    with pytest.raises(ValidationError):
        command(organization_id=UUID(int=0))
    with pytest.raises(ValidationError):
        command(organization_id=str(ORG))
    with pytest.raises(ValidationError):
        command(changed_fields=frozenset({"a" * 65}))


def test_private_evaluator_cannot_accept_dict_evidence_or_unbound_action():
    assert (
        _evaluate(command(), A.METADATA_READ, {"actor_role": "owner"}).reason
        == R.INVALID_EVIDENCE
    )
    assert _evaluate(command(), "unknown", evidence()).reason == R.UNKNOWN_ACTION
    assert (
        _evaluate(command(), A.METADATA_UPDATE, evidence()).reason == R.INVALID_REQUEST
    )
    assert _evaluate(command(), A.METADATA_READ, None).reason == R.ACCOUNT_MISSING


def test_result_is_immutable_minimal_and_not_a_reusable_grant():
    result = _evaluate(command(), A.METADATA_READ, evidence())
    with pytest.raises(FrozenInstanceError):
        result.decision = D.DENY
    assert result.safe_code == "organization_assessment_eligible"
    assert not hasattr(result, "actor_user_id") and not hasattr(result, "context")


@pytest.fixture
def resolver():
    with patch(
        "pipesentinel.identity.organization_action_services.OrganizationActionRepository",
        autospec=True,
    ) as cls:
        cls.return_value.resolve.return_value = evidence()
        yield cls.return_value


def test_service_always_resolves_fresh_and_discards_evidence(resolver):
    with Session() as session:
        assert (
            assess_organization_action(session, PRINCIPAL, command()).decision
            == D.ALLOW
        )
        resolver.resolve.return_value = replace(
            evidence(), actor_member_status="revoked"
        )
        assert (
            assess_organization_action(session, PRINCIPAL, command()).decision == D.DENY
        )
        assert not session.in_transaction()
    assert resolver.resolve.call_count == 2


def test_model_copy_cannot_smuggle_non_contract_authority(resolver):
    forged = command().model_copy(update={"actor_role": "owner"})
    with Session() as session:
        assert (
            assess_organization_action(session, PRINCIPAL, forged).reason
            == R.INVALID_REQUEST
        )
    resolver.resolve.assert_not_called()


def test_public_service_accepts_no_caller_supplied_evidence(resolver):
    with Session() as session, pytest.raises(TypeError):
        assess_organization_action(session, PRINCIPAL, command(), evidence=evidence())
    resolver.resolve.assert_not_called()


@pytest.mark.parametrize(
    "principal",
    [object(), {"issuer": "fake", "subject": "owner"}, VerifiedPrincipal("", "")],
)
def test_untrusted_principal_never_queries(resolver, principal):
    with Session() as session:
        assert (
            assess_organization_action(session, principal, command()).reason
            == R.UNTRUSTED_PRINCIPAL
        )
    resolver.resolve.assert_not_called()


def test_unknown_action_and_constructed_request_fail_without_query_or_payload_logs(
    resolver,
):
    with Session() as session:
        assert (
            assess_organization_action(
                session, PRINCIPAL, command(action="unknown")
            ).reason
            == R.UNKNOWN_ACTION
        )
        forged = Request.model_construct(action=123, organization_id=ORG)
        with warnings.catch_warnings(record=True) as caught:
            assert (
                assess_organization_action(session, PRINCIPAL, forged).reason
                == R.INVALID_REQUEST
            )
        assert not caught
    resolver.resolve.assert_not_called()


def test_enclosing_transaction_is_never_committed(resolver):
    with Session() as session, session.begin(), pytest.raises(InvalidIdentityState):
        assess_organization_action(session, PRINCIPAL, command())
    resolver.resolve.assert_not_called()


def test_persistence_errors_are_sanitized_and_session_is_clean(resolver):
    resolver.resolve.side_effect = OperationalError(
        "private SQL", {}, Exception("private credentials")
    )
    with (
        Session() as session,
        pytest.raises(OrganizationAssessmentUnavailable) as failure,
    ):
        assess_organization_action(session, PRINCIPAL, command())
    assert str(failure.value) == "organization_assessment_unavailable"
    assert not session.in_transaction()


def test_ambiguous_rows_fail_closed_in_clean_transaction(resolver):
    resolver.resolve.side_effect = InvalidIdentityState
    with Session() as session:
        assert (
            assess_organization_action(session, PRINCIPAL, command()).reason
            == R.INVALID_EVIDENCE
        )
        assert not session.in_transaction()


@pytest.mark.parametrize("action", [A.METADATA_READ, A.MEMBER_REMOVE, A.MEMBER_ADD])
def test_repository_uses_one_bounded_narrow_snapshot(action):
    session = MagicMock(spec=Session)
    session.execute.return_value.all.return_value = []
    repository = OrganizationActionRepository(session)
    assert repository.resolve(PRINCIPAL, command(action), action) is None
    assert session.execute.call_count == 1
    query = session.execute.call_args.args[0]
    sql = str(query.compile(dialect=postgresql.dialect()))
    assert sql.startswith("SELECT ") and "LIMIT" in sql
    assert 2 in query.compile().params.values()
    for forbidden in (
        "email",
        "display_name",
        "contact_email",
        "workspace_memberships",
        "secret_verifier",
        "FOR UPDATE",
    ):
        assert forbidden not in sql
    if action == A.MEMBER_REMOVE:
        assert list(query.compile().params.values()).count(ORG) >= 1
        assert TARGET_MEMBER in query.compile().params.values()
    session.commit.assert_not_called()


def test_repository_ambiguous_identity_does_not_pick_a_row():
    session = MagicMock(spec=Session)
    session.execute.return_value.all.return_value = [object(), object()]
    with pytest.raises(InvalidIdentityState):
        OrganizationActionRepository(session).resolve(
            PRINCIPAL, command(), A.METADATA_READ
        )
