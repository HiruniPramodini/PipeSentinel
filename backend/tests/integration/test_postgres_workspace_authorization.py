"""Workspace authorization integration tests, gated by exact isolated approval.

These tests require the separately approved runtime column grants to have been
applied to the exact test target. They never apply grants or migrations.
"""

import os
from collections.abc import Iterator
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from _organization_contract import READS, assert_isolated_head, require_head_approval
from sqlalchemy import create_engine, delete, event, insert, text, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from pipesentinel.identity.models import (
    Organization,
    OrganizationMembership,
    User,
    UserIdentity,
    Workspace,
    WorkspaceMembership,
)
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.workspace_action_services import assess_workspace_action
from pipesentinel.identity.workspace_actions import AssessmentDecision as D
from pipesentinel.identity.workspace_actions import (
    PipelineDetail,
    PipelineListItem,
    WorkspaceDetail,
)
from pipesentinel.identity.workspace_actions import WorkspaceAction as A
from pipesentinel.identity.workspace_actions import (
    WorkspaceAssessmentRequest as Request,
)
from pipesentinel.platform.database import models  # noqa: F401
from pipesentinel.platform.database.base import Base
from pipesentinel.platform.database.safety import validate_test_targets
from pipesentinel.registry.models import Pipeline

pytestmark = pytest.mark.integration

WORKSPACE_READS = READS | {
    *(
        ("workspaces", column)
        for column in (
            "id",
            "organization_id",
            "is_active",
            "name",
            "slug",
            "description",
        )
    ),
    *(
        ("workspace_memberships", column)
        for column in (
            "organization_id",
            "workspace_id",
            "organization_membership_id",
            "role",
            "status",
        )
    ),
    *(
        ("pipelines", column)
        for column in (
            "id",
            "organization_id",
            "workspace_id",
            "is_active",
            "external_id",
            "name",
            "slug",
            "pipeline_type",
            "description",
        )
    ),
}


@pytest.fixture(scope="module")
def workspace_engines() -> Iterator[tuple[Engine, Engine]]:
    if (
        os.environ.get("PIPESENTINEL_TEST_WORKSPACE_AUTHORIZATION_APPROVED")
        != "pipesentinel_test"
    ):
        pytest.skip("Separate exact-target workspace synthetic-test approval required")
    migration = os.environ.get("PIPESENTINEL_TEST_MIGRATION_DATABASE_URL")
    runtime = os.environ.get("PIPESENTINEL_TEST_DATABASE_URL")
    if not migration or not runtime:
        pytest.fail("Explicit isolated test URLs required")
    require_head_approval()
    urls = validate_test_targets(
        migration,
        runtime,
        os.environ.get("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES"),
    )
    if any(url.port != 15432 for url in urls):
        pytest.fail("Expected isolated pipesentinel_test target on port 15432")
    engines = tuple(
        create_engine(
            url,
            echo=False,
            hide_parameters=True,
            isolation_level="READ COMMITTED",
            pool_size=4,
            max_overflow=0,
            pool_timeout=5,
            connect_args={
                "connect_timeout": 3,
                "options": "-c statement_timeout=5000 -c lock_timeout=3000",
            },
        )
        for url in urls
    )
    try:
        assert_isolated_head(
            engines[0], engines[1], Base.metadata, expected_reads=WORKSPACE_READS
        )
        yield engines[0], engines[1]
    finally:
        for engine in engines:
            engine.dispose()


@dataclass(frozen=True)
class WorkspaceGraph:
    organization_id: UUID
    foreign_organization_id: UUID
    workspace_id: UUID
    sibling_workspace_id: UUID
    issuer: str
    actors: dict[tuple[str, str], tuple[UUID, str]]
    active_pipeline_ids: frozenset[UUID]
    inactive_pipeline_id: UUID
    sibling_pipeline_id: UUID
    foreign_pipeline_id: UUID

    def principal(self, role: str, grant: str) -> VerifiedPrincipal:
        return VerifiedPrincipal(self.issuer, self.actors[(role, grant)][1])

    def request(self, action: A, role: str, grant: str, **changes) -> Request:
        values = {
            "action": action.value,
            "organization_id": self.organization_id,
            "workspace_id": self.workspace_id,
        }
        if action == A.PIPELINE_VIEW_DETAILS:
            values["pipeline_id"] = min(self.active_pipeline_ids, key=str)
        values.update(changes)
        return Request.model_validate(values)


@pytest.fixture
def workspace_graph(workspace_engines) -> Iterator[WorkspaceGraph]:
    migrator = workspace_engines[0]
    marker = "workspace-policy-" + uuid4().hex
    users: dict[tuple[str, str], UUID] = {}
    subjects: dict[tuple[str, str], str] = {}
    memberships: list[UUID] = []
    grant_memberships: list[UUID] = []
    issuer = "https://workspace-tests.example/" + marker
    with migrator.begin() as connection:
        org_id = connection.execute(
            insert(Organization)
            .values(name=marker, slug=marker)
            .returning(Organization.id)
        ).scalar_one()
        foreign_org_id = connection.execute(
            insert(Organization)
            .values(name=marker + " foreign", slug=marker + "-foreign")
            .returning(Organization.id)
        ).scalar_one()
        workspace_id = connection.execute(
            insert(Workspace)
            .values(organization_id=org_id, name="Primary", slug="primary")
            .returning(Workspace.id)
        ).scalar_one()
        sibling_workspace_id = connection.execute(
            insert(Workspace)
            .values(organization_id=org_id, name="Sibling", slug="sibling")
            .returning(Workspace.id)
        ).scalar_one()
        foreign_workspace_id = connection.execute(
            insert(Workspace)
            .values(organization_id=foreign_org_id, name="Foreign", slug="foreign")
            .returning(Workspace.id)
        ).scalar_one()
        for role in ("owner", "admin", "member"):
            for grant in ("none", "viewer", "operator"):
                subject = role + "-" + grant
                user_id = connection.execute(
                    insert(User)
                    .values(display_name=marker + " " + subject)
                    .returning(User.id)
                ).scalar_one()
                connection.execute(
                    insert(UserIdentity).values(
                        user_id=user_id, issuer=issuer, subject=subject
                    )
                )
                membership_id = connection.execute(
                    insert(OrganizationMembership)
                    .values(
                        organization_id=org_id,
                        user_id=user_id,
                        role=role,
                    )
                    .returning(OrganizationMembership.id)
                ).scalar_one()
                memberships.append(membership_id)
                users[(role, grant)] = user_id
                subjects[(role, grant)] = subject
                if grant != "none":
                    connection.execute(
                        insert(WorkspaceMembership).values(
                            organization_id=org_id,
                            workspace_id=workspace_id,
                            organization_membership_id=membership_id,
                            role=grant,
                        )
                    )
                    grant_memberships.append(membership_id)
        active_ids = (
            connection.execute(
                insert(Pipeline)
                .values(
                    [
                        {
                            "organization_id": org_id,
                            "workspace_id": workspace_id,
                            "external_id": f"external-{index}",
                            "name": f"Pipeline {index}",
                            "slug": f"pipeline-{index}",
                            "pipeline_type": "data",
                        }
                        for index in range(102)
                    ]
                )
                .returning(Pipeline.id)
            )
            .scalars()
            .all()
        )
        inactive_id = connection.execute(
            insert(Pipeline)
            .values(
                organization_id=org_id,
                workspace_id=workspace_id,
                external_id="inactive",
                name="Inactive",
                slug="inactive",
                pipeline_type="ml",
                is_active=False,
            )
            .returning(Pipeline.id)
        ).scalar_one()
        sibling_id = connection.execute(
            insert(Pipeline)
            .values(
                organization_id=org_id,
                workspace_id=sibling_workspace_id,
                external_id="sibling",
                name="Sibling pipeline",
                slug="sibling-pipeline",
                pipeline_type="data",
            )
            .returning(Pipeline.id)
        ).scalar_one()
        foreign_id = connection.execute(
            insert(Pipeline)
            .values(
                organization_id=foreign_org_id,
                workspace_id=foreign_workspace_id,
                external_id="foreign",
                name="Foreign pipeline",
                slug="foreign-pipeline",
                pipeline_type="data",
            )
            .returning(Pipeline.id)
        ).scalar_one()

    graph = WorkspaceGraph(
        org_id,
        foreign_org_id,
        workspace_id,
        sibling_workspace_id,
        issuer,
        {key: (users[key], subject) for key, subject in subjects.items()},
        frozenset(active_ids),
        inactive_id,
        sibling_id,
        foreign_id,
    )
    try:
        yield graph
    finally:
        with migrator.begin() as connection:
            assert connection.execute(
                text("SELECT current_database(),current_user")
            ).one() == (
                "pipesentinel_test",
                "pipesentinel_migrator",
            )
            connection.execute(
                delete(Pipeline).where(
                    Pipeline.organization_id.in_((org_id, foreign_org_id))
                )
            )
            connection.execute(
                delete(WorkspaceMembership).where(
                    WorkspaceMembership.organization_membership_id.in_(
                        grant_memberships
                    )
                )
            )
            connection.execute(
                delete(OrganizationMembership).where(
                    OrganizationMembership.id.in_(memberships)
                )
            )
            connection.execute(
                delete(UserIdentity).where(
                    UserIdentity.issuer == issuer,
                    UserIdentity.user_id.in_(list(users.values())),
                )
            )
            connection.execute(
                delete(Workspace).where(
                    Workspace.id.in_(
                        (workspace_id, sibling_workspace_id, foreign_workspace_id)
                    )
                )
            )
            connection.execute(
                delete(Organization).where(
                    Organization.id.in_((org_id, foreign_org_id))
                )
            )
            connection.execute(delete(User).where(User.id.in_(list(users.values()))))


def assess(
    runtime: Engine, graph: WorkspaceGraph, role: str, grant: str, action: A, **changes
):
    with Session(runtime, autoflush=False) as session:
        try:
            result = assess_workspace_action(
                session,
                graph.principal(role, grant),
                graph.request(action, role, grant, **changes),
            )
            assert not session.new and not session.dirty and not session.deleted
            return result
        finally:
            assert not session.in_transaction()


def test_owner_admin_member_grants_and_active_pipeline_read_isolation(
    workspace_engines, workspace_graph
):
    runtime = workspace_engines[1]
    graph = workspace_graph
    for role in ("owner", "admin", "member"):
        assert assess(runtime, graph, role, "none", A.VIEW_DETAILS).decision == D.DENY
        assert (
            assess(runtime, graph, role, "none", A.PIPELINE_CREATE).decision == D.DENY
        )
        assert (
            assess(runtime, graph, role, "viewer", A.VIEW_DETAILS).decision == D.ALLOW
        )
        assert (
            assess(runtime, graph, role, "viewer", A.PIPELINE_CREATE).decision == D.DENY
        )
        assert (
            assess(runtime, graph, role, "operator", A.PIPELINE_CREATE).decision
            == D.ALLOW
        )
    detail = assess(runtime, graph, "member", "viewer", A.VIEW_DETAILS)
    assert isinstance(detail.payload, WorkspaceDetail)
    assert set(detail.payload.__dataclass_fields__) == {
        "id",
        "name",
        "slug",
        "description",
    }

    listing = assess(runtime, graph, "owner", "operator", A.PIPELINE_LIST)
    assert listing.decision == D.ALLOW
    assert isinstance(listing.payload, tuple)
    assert len(listing.payload) == 50
    assert all(isinstance(item, PipelineListItem) for item in listing.payload)
    assert {item.id for item in listing.payload} <= graph.active_pipeline_ids
    assert all(
        set(item.__dataclass_fields__)
        == {"id", "external_id", "name", "slug", "pipeline_type"}
        for item in listing.payload
    )

    maximum = assess(runtime, graph, "admin", "viewer", A.PIPELINE_LIST, page_size=100)
    assert isinstance(maximum.payload, tuple) and len(maximum.payload) == 100
    last_page = assess(
        runtime, graph, "admin", "viewer", A.PIPELINE_LIST, page_size=100, offset=100
    )
    assert isinstance(last_page.payload, tuple) and len(last_page.payload) == 2


def test_pipeline_detail_binds_workspace_and_rejects_inactive_or_foreign_ids(
    workspace_engines, workspace_graph
):
    runtime, graph = workspace_engines[1], workspace_graph
    pipeline_id = min(graph.active_pipeline_ids, key=str)
    detail = assess(
        runtime,
        graph,
        "member",
        "viewer",
        A.PIPELINE_VIEW_DETAILS,
        pipeline_id=pipeline_id,
    )
    assert detail.decision == D.ALLOW
    assert isinstance(detail.payload, PipelineDetail)
    assert set(detail.payload.__dataclass_fields__) == {
        "id",
        "external_id",
        "name",
        "slug",
        "pipeline_type",
        "description",
    }
    assert (
        assess(
            runtime,
            graph,
            "member",
            "viewer",
            A.PIPELINE_VIEW_DETAILS,
            pipeline_id=graph.inactive_pipeline_id,
        ).decision
        == D.DENY
    )
    assert (
        assess(
            runtime,
            graph,
            "member",
            "viewer",
            A.PIPELINE_VIEW_DETAILS,
            pipeline_id=graph.sibling_pipeline_id,
        ).decision
        == D.DENY
    )
    assert (
        assess(
            runtime,
            graph,
            "member",
            "viewer",
            A.PIPELINE_VIEW_DETAILS,
            pipeline_id=graph.foreign_pipeline_id,
        ).decision
        == D.DENY
    )


def test_cross_organization_workspace_selector_is_denied(
    workspace_engines, workspace_graph
):
    runtime, graph = workspace_engines[1], workspace_graph
    request = graph.request(
        A.VIEW_DETAILS,
        "owner",
        "operator",
        organization_id=graph.foreign_organization_id,
    )
    with Session(runtime, autoflush=False) as session:
        result = assess_workspace_action(
            session, graph.principal("owner", "operator"), request
        )
    assert result.decision == D.DENY
    assert result.payload is None


def test_revoked_grant_is_re_resolved_for_each_assessment(
    workspace_engines, workspace_graph
):
    migrator, runtime = workspace_engines
    graph = workspace_graph
    subject_user_id = graph.actors[("member", "operator")][0]
    assert (
        assess(runtime, graph, "member", "operator", A.PIPELINE_CREATE).decision
        == D.ALLOW
    )
    with migrator.begin() as connection:
        membership_id = connection.execute(
            text(
                "SELECT id FROM app.organization_memberships "
                "WHERE organization_id=:org AND user_id=:user"
            ),
            {"org": graph.organization_id, "user": subject_user_id},
        ).scalar_one()
        connection.execute(
            update(WorkspaceMembership)
            .where(
                WorkspaceMembership.organization_membership_id == membership_id,
                WorkspaceMembership.workspace_id == graph.workspace_id,
            )
            .values(status="revoked")
        )
    result = assess(runtime, graph, "member", "operator", A.PIPELINE_CREATE)
    assert result.decision == D.DENY


def test_assessment_uses_only_selects(workspace_engines, workspace_graph):
    runtime, graph = workspace_engines[1], workspace_graph
    statements: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(runtime, "before_cursor_execute", record)
    try:
        assess(runtime, graph, "owner", "operator", A.PIPELINE_LIST)
    finally:
        event.remove(runtime, "before_cursor_execute", record)
    assert len(statements) == 1
    assert all(
        statement.lstrip().upper().startswith("SELECT ") for statement in statements
    )
