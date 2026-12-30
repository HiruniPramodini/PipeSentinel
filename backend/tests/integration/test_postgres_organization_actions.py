"""Read-only runtime assessments; isolated migrator owns tracked synthetic fixtures."""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from _organization_contract import assert_head_acl, assert_isolated_head
from sqlalchemy import delete, event, insert, select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from test_postgres_organization_provisioning import organization_engines  # noqa: F401

from pipesentinel.identity.models import (
    Organization,
    OrganizationMembership,
    User,
    UserIdentity,
)
from pipesentinel.identity.organization_action_repository import (
    OrganizationActionRepository,
)
from pipesentinel.identity.organization_action_services import (
    assess_organization_action,
)
from pipesentinel.identity.organization_actions import AssessmentDecision as D
from pipesentinel.identity.organization_actions import AssessmentReason as R
from pipesentinel.identity.organization_actions import OrganizationAction as A
from pipesentinel.identity.organization_actions import (
    OrganizationAssessmentRequest as Request,
)
from pipesentinel.identity.organization_actions import OrganizationAssessmentUnavailable
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.platform.database import models  # noqa: F401
from pipesentinel.platform.database.base import Base

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def policy_database(request):
    if (
        os.environ.get("PIPESENTINEL_TEST_ORGANIZATION_POLICY_APPROVED")
        != "pipesentinel_test"
    ):
        pytest.skip("Exact-target assessment synthetic-write/cleanup approval required")
    engines = request.getfixturevalue("organization_engines")
    assert_isolated_head(engines[0], engines[1], Base.metadata)
    return engines


@dataclass(frozen=True)
class Graph:
    org: UUID
    foreign_org: UUID
    issuer: str
    users: dict[str, UUID]
    memberships: dict[str, UUID]

    def principal(self, role):
        return VerifiedPrincipal(self.issuer, role)

    def command(self, action=A.METADATA_READ, **changes):
        values = {"action": action.value, "organization_id": self.org}
        if action == A.METADATA_UPDATE:
            values["changed_fields"] = frozenset({"name"})
        values.update(changes)
        return Request(**values)


@pytest.fixture
def graph(policy_database):
    marker = "policy-" + uuid4().hex
    users = {}
    memberships = {}
    with policy_database[0].begin() as c:
        org = c.execute(
            insert(Organization)
            .values(name=marker, slug=marker)
            .returning(Organization.id)
        ).scalar_one()
        foreign = c.execute(
            insert(Organization)
            .values(name=marker, slug=marker + "-foreign")
            .returning(Organization.id)
        ).scalar_one()
        for role in ("owner", "admin", "member", "foreign", "candidate"):
            user = c.execute(
                insert(User).values(display_name=marker + role).returning(User.id)
            ).scalar_one()
            users[role] = user
            c.execute(
                insert(UserIdentity).values(
                    user_id=user,
                    issuer="https://policy-tests.example/" + marker,
                    subject=role,
                )
            )
            if role != "candidate":
                memberships[role] = c.execute(
                    insert(OrganizationMembership)
                    .values(
                        organization_id=foreign if role == "foreign" else org,
                        user_id=user,
                        role="member" if role == "foreign" else role,
                    )
                    .returning(OrganizationMembership.id)
                ).scalar_one()
    scenario = Graph(
        org, foreign, "https://policy-tests.example/" + marker, users, memberships
    )
    try:
        yield scenario
    finally:
        with policy_database[0].begin() as c:
            assert c.execute(text("SELECT current_database(),current_user")).one() == (
                "pipesentinel_test",
                "pipesentinel_migrator",
            )
            c.execute(
                delete(UserIdentity).where(
                    UserIdentity.issuer == scenario.issuer,
                    UserIdentity.user_id.in_(users.values()),
                )
            )
            c.execute(
                delete(OrganizationMembership).where(
                    OrganizationMembership.id.in_(memberships.values()),
                    OrganizationMembership.organization_id.in_([org, foreign]),
                )
            )
            c.execute(delete(Organization).where(Organization.id.in_([org, foreign])))
            c.execute(delete(User).where(User.id.in_(users.values())))


def assess(engine, graph, role, command):
    with Session(engine, autoflush=False) as session:
        try:
            return assess_organization_action(session, graph.principal(role), command)
        finally:
            assert not session.in_transaction()
            assert not session.new and not session.dirty and not session.deleted


@pytest.mark.parametrize("role", ["owner", "admin", "member"])
def test_populated_runtime_resolution_and_no_projection_expansion(
    policy_database, graph, role
):
    queries = []

    def record(conn, cursor, statement, parameters, context, executemany):
        queries.append(statement)

    event.listen(policy_database[1], "before_cursor_execute", record)
    try:
        result = assess(policy_database[1], graph, role, graph.command())
    finally:
        event.remove(policy_database[1], "before_cursor_execute", record)
    assert result.decision == D.ALLOW and result.operation_available is False
    assert len(queries) == 1 and queries[0].startswith("SELECT ")
    assert not any(
        word in queries[0]
        for word in (
            "display_name",
            "contact_email",
            "workspace_memberships",
            "FOR UPDATE",
        )
    )


@pytest.mark.parametrize(
    "role,target,action,expected",
    [
        ("admin", "member", A.MEMBER_REMOVE, D.ALLOW),
        ("admin", "admin", A.MEMBER_REMOVE, D.DENY),
        ("admin", "owner", A.MEMBER_REMOVE, D.DENY),
        ("owner", "member", A.ADMIN_PROMOTE, D.ALLOW),
        ("admin", "member", A.ADMIN_PROMOTE, D.DENY),
        ("owner", "admin", A.ADMIN_DEMOTE, D.ALLOW),
        ("owner", "admin", A.ADMIN_REMOVE, D.ALLOW),
        ("owner", "owner", A.OWNER_CHANGE, D.DEFERRED),
    ],
)
def test_persisted_target_role_controls_assessment(
    policy_database, graph, role, target, action, expected
):
    result = assess(
        policy_database[1],
        graph,
        role,
        graph.command(action, target_membership_id=graph.memberships[target]),
    )
    assert result.decision == expected and result.operation_available is False


def test_cross_org_actor_target_and_uuid_substitution_fail_closed(
    policy_database, graph
):
    runtime = policy_database[1]
    cases = [
        ("foreign", graph.command()),
        ("owner", graph.command(organization_id=graph.foreign_org)),
        (
            "owner",
            graph.command(
                A.MEMBER_REMOVE, target_membership_id=graph.memberships["foreign"]
            ),
        ),
        ("owner", graph.command(A.MEMBER_REMOVE, target_membership_id=uuid4())),
    ]
    results = [assess(runtime, graph, role, command) for role, command in cases]
    assert all(result.decision == D.DENY for result in results)
    assert {result.safe_code for result in results} == {
        "organization_assessment_denied"
    }


@pytest.mark.parametrize(
    "table,key,field,value",
    [
        (User, "owner", "status", "suspended"),
        (User, "owner", "status", "archived"),
        (Organization, "org", "status", "suspended"),
        (OrganizationMembership, "owner", "status", "revoked"),
        (OrganizationMembership, "owner", "status", "suspended"),
        (OrganizationMembership, "member", "status", "revoked"),
        (User, "member", "status", "suspended"),
    ],
)
def test_actor_org_and_target_inactive_state_denies(
    policy_database, graph, table, key, field, value
):
    identifier = (
        graph.org
        if table is Organization
        else (graph.users[key] if table is User else graph.memberships[key])
    )
    with policy_database[0].begin() as c:
        c.execute(update(table).where(table.id == identifier).values(**{field: value}))
    command = graph.command(
        A.MEMBER_REMOVE, target_membership_id=graph.memberships["member"]
    )
    assert assess(policy_database[1], graph, "owner", command).decision == D.DENY


def test_member_add_is_eligibility_not_enrollment_or_reinstatement(
    policy_database, graph
):
    command = graph.command(A.MEMBER_ADD, target_user_id=graph.users["candidate"])
    assert assess(policy_database[1], graph, "admin", command).decision == D.ALLOW
    with policy_database[0].connect() as c:
        assert (
            c.execute(
                select(OrganizationMembership.id).where(
                    OrganizationMembership.organization_id == graph.org,
                    OrganizationMembership.user_id == graph.users["candidate"],
                )
            ).first()
            is None
        )
    existing = command.model_copy(update={"target_user_id": graph.users["member"]})
    assert assess(policy_database[1], graph, "admin", existing).decision == D.DENY


def test_unknown_identity_and_case_mismatch_do_not_inherit_membership(
    policy_database, graph
):
    with Session(policy_database[1]) as session:
        for principal in (
            VerifiedPrincipal(graph.issuer, "OWNER"),
            VerifiedPrincipal(graph.issuer + "/other", "owner"),
        ):
            assert (
                assess_organization_action(session, principal, graph.command()).reason
                == R.ACCOUNT_MISSING
            )


def test_workspace_evidence_is_not_obtained_using_migrator_or_client_flag(
    policy_database, graph
):
    for role in ("owner", "admin", "member"):
        result = assess(policy_database[1], graph, role, graph.command(A.PIPELINE_READ))
        assert (
            result.reason == R.WORKSPACE_EVIDENCE_UNAVAILABLE
            and result.operation_available is False
        )


def test_directory_assessment_never_fetches_or_returns_directory_data(
    policy_database, graph
):
    result = assess(
        policy_database[1], graph, "member", graph.command(A.DIRECTORY_READ)
    )
    assert result.decision == D.ALLOW and result.operation_available is False
    assert not hasattr(result, "members") and not hasattr(result, "context")
    with policy_database[1].connect() as c, pytest.raises(DBAPIError) as failure:
        c.execute(select(User.display_name))
    assert failure.value.orig.sqlstate == "42501"


@pytest.mark.parametrize("after_snapshot", [False, True])
def test_committed_revocation_and_snapshot_lifetime(
    policy_database, graph, monkeypatch, after_snapshot
):
    reached = threading.Event()
    release = threading.Event()
    original = OrganizationActionRepository.resolve

    def paused(self, *args):
        value = original(self, *args) if after_snapshot else None
        reached.set()
        assert release.wait(5), "Test interleaving timed out"
        return value if after_snapshot else original(self, *args)

    with monkeypatch.context() as patcher:
        patcher.setattr(OrganizationActionRepository, "resolve", paused)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(
                assess,
                policy_database[1],
                graph,
                "admin",
                graph.command(A.METADATA_UPDATE),
            )
            try:
                assert reached.wait(5)
                with policy_database[0].begin() as c:
                    c.execute(
                        update(OrganizationMembership)
                        .where(OrganizationMembership.id == graph.memberships["admin"])
                        .values(status="revoked")
                    )
                release.set()
                result = future.result(timeout=5)
            finally:
                release.set()
    assert result.decision == (D.ALLOW if after_snapshot else D.DENY)
    assert result.operation_available is False
    with pytest.raises(TypeError):
        bool(result)
    assert (
        assess(
            policy_database[1], graph, "admin", graph.command(A.METADATA_UPDATE)
        ).decision
        == D.DENY
    )


def test_target_role_change_invalidates_next_ordinary_member_assessment(
    policy_database, graph, monkeypatch
):
    command = graph.command(
        A.MEMBER_REMOVE, target_membership_id=graph.memberships["member"]
    )
    reached, release = threading.Event(), threading.Event()
    original = OrganizationActionRepository.resolve

    def paused(self, *args):
        value = original(self, *args)
        reached.set()
        assert release.wait(5), "Test interleaving timed out"
        return value

    with monkeypatch.context() as patcher:
        patcher.setattr(OrganizationActionRepository, "resolve", paused)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(assess, policy_database[1], graph, "admin", command)
            try:
                assert reached.wait(5)
                with policy_database[0].begin() as c:
                    c.execute(
                        update(OrganizationMembership)
                        .where(OrganizationMembership.id == graph.memberships["member"])
                        .values(role="admin")
                    )
                release.set()
                first = future.result(timeout=5)
            finally:
                release.set()
    assert first.decision == D.ALLOW
    assert assess(policy_database[1], graph, "admin", command).decision == D.DENY
    assert first.operation_available is False


def test_failed_evidence_query_rolls_back_and_runtime_session_remains_usable(
    policy_database, graph, monkeypatch
):
    original = OrganizationActionRepository.resolve

    def broken(self, *args):
        self._session.execute(text("SELECT 1/0"))
        return original(self, *args)

    with Session(policy_database[1]) as session:
        with monkeypatch.context() as patcher:
            patcher.setattr(OrganizationActionRepository, "resolve", broken)
            with pytest.raises(OrganizationAssessmentUnavailable) as failure:
                assess_organization_action(
                    session, graph.principal("owner"), graph.command()
                )
        assert (
            str(failure.value) == "organization_assessment_unavailable"
            and not session.in_transaction()
        )
        assert (
            assess_organization_action(
                session, graph.principal("owner"), graph.command()
            ).decision
            == D.ALLOW
        )


def test_runtime_grants_remain_exact_after_assessments(policy_database, graph):
    assess(policy_database[1], graph, "owner", graph.command())
    with policy_database[1].connect() as c:
        assert_head_acl(c, Base.metadata)
