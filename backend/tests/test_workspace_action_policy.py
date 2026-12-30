"""Workspace authorization cells, projections, and fresh read assessment boundary."""

from dataclasses import FrozenInstanceError, asdict, fields, replace
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import InvalidIdentityState
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.workspace_action_policy import (
    _evaluate,
    _WorkspaceAuthorizationEvidence,
)
from pipesentinel.identity.workspace_action_repository import (
    WorkspaceActionRepository,
    _WorkspaceResolution,
)
from pipesentinel.identity.workspace_action_services import assess_workspace_action
from pipesentinel.identity.workspace_actions import (
    PIPELINE_TARGET_ACTIONS,
    PipelineDetail,
    PipelineListItem,
    WorkspaceAssessmentUnavailable,
    WorkspaceDetail,
)
from pipesentinel.identity.workspace_actions import AssessmentDecision as D
from pipesentinel.identity.workspace_actions import WorkspaceAction as A
from pipesentinel.identity.workspace_actions import WorkspaceAssessmentReason as R
from pipesentinel.identity.workspace_actions import (
    WorkspaceAssessmentRequest as Request,
)

ACTOR, ORG, MEMBERSHIP, WORKSPACE, PIPELINE = (uuid4() for _ in range(5))
PRINCIPAL = VerifiedPrincipal("https://workspace.example", "human-1")
SUPPORTED_READS = {
    A.VIEW_DETAILS,
    A.PIPELINE_LIST,
    A.PIPELINE_VIEW_DETAILS,
}


def command(action: A | str = A.VIEW_DETAILS, **changes) -> Request:
    action_name = action.value if isinstance(action, A) else action
    values = {
        "action": action_name,
        "organization_id": ORG,
        "workspace_id": WORKSPACE,
    }
    if action in PIPELINE_TARGET_ACTIONS:
        values["pipeline_id"] = PIPELINE
    values.update(changes)
    return Request.model_validate(cast(Any, values))


def evidence(**changes) -> _WorkspaceAuthorizationEvidence:
    values = {
        "mapped_user_id": ACTOR,
        "user_id": ACTOR,
        "user_status": "active",
        "organization_id": ORG,
        "organization_status": "active",
        "organization_membership_id": MEMBERSHIP,
        "membership_organization_id": ORG,
        "membership_user_id": ACTOR,
        "organization_role": "owner",
        "membership_status": "active",
        "workspace_id": WORKSPACE,
        "workspace_organization_id": ORG,
        "workspace_is_active": True,
        "workspace_name": "Primary",
        "workspace_slug": "primary",
        "workspace_description": "Workspace description",
        "grant_organization_id": ORG,
        "grant_workspace_id": WORKSPACE,
        "grant_organization_membership_id": MEMBERSHIP,
        "grant_role": "viewer",
        "grant_status": "active",
    }
    values.update(changes)
    return _WorkspaceAuthorizationEvidence(**cast(Any, values))


def test_all_144_role_grant_action_cells_match_approved_policy():
    assert len(A) == 16
    assert (
        len(
            {
                (role, grant, action)
                for role in ("owner", "admin", "member")
                for grant in (None, "viewer", "operator")
                for action in A
            }
        )
        == 144
    )
    for role in ("owner", "admin", "member"):
        for grant in (None, "viewer", "operator"):
            current = evidence(
                organization_role=role,
                grant_organization_id=ORG if grant else None,
                grant_workspace_id=WORKSPACE if grant else None,
                grant_organization_membership_id=MEMBERSHIP if grant else None,
                grant_role=grant,
                grant_status="active" if grant else None,
            )
            for action in A:
                actual = _evaluate(command(action), action, current).decision
                expected = (
                    D.DENY
                    if grant is None
                    else D.ALLOW
                    if action in SUPPORTED_READS
                    or (action == A.PIPELINE_CREATE and grant == "operator")
                    else D.DENY
                    if action == A.PIPELINE_CREATE
                    else D.DEFERRED
                )
                assert actual == expected, (role, grant, action, actual, expected)


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"user_id": None, "mapped_user_id": None}, R.INVALID_EVIDENCE),
        ({"user_status": "suspended"}, R.ACTOR_INACTIVE),
        ({"organization_id": None}, R.ORGANIZATION_MISSING),
        ({"organization_status": "archived"}, R.ORGANIZATION_INACTIVE),
        ({"organization_membership_id": None}, R.MEMBERSHIP_MISSING),
        ({"membership_status": "suspended"}, R.MEMBERSHIP_INACTIVE),
        ({"organization_role": "superadmin"}, R.INVALID_EVIDENCE),
        ({"workspace_id": None}, R.WORKSPACE_MISSING),
        ({"workspace_organization_id": uuid4()}, R.INVALID_EVIDENCE),
        ({"workspace_is_active": False}, R.WORKSPACE_INACTIVE),
        ({"grant_organization_id": None}, R.GRANT_MISSING),
        ({"grant_status": "revoked"}, R.GRANT_REVOKED),
        ({"grant_status": "suspended"}, R.INVALID_EVIDENCE),
        ({"grant_role": "administrator"}, R.INVALID_EVIDENCE),
        ({"grant_workspace_id": uuid4()}, R.INVALID_EVIDENCE),
        ({"grant_organization_membership_id": uuid4()}, R.INVALID_EVIDENCE),
        ({"workspace_name": None}, R.INVALID_EVIDENCE),
    ],
)
def test_invalid_or_inconsistent_evidence_fails_closed(changes, reason):
    result = _evaluate(command(), A.VIEW_DETAILS, evidence(**changes))
    assert result.decision == D.DENY
    assert result.reason == reason
    assert result.payload is None


@pytest.mark.parametrize("role", ["owner", "admin", "member"])
def test_organization_role_never_supplies_or_elevates_workspace_access(role):
    missing = evidence(
        organization_role=role,
        grant_organization_id=None,
        grant_workspace_id=None,
        grant_organization_membership_id=None,
        grant_role=None,
        grant_status=None,
    )
    assert _evaluate(command(), A.VIEW_DETAILS, missing).reason == R.GRANT_MISSING
    viewer = evidence(organization_role=role, grant_role="viewer")
    assert (
        _evaluate(command(A.PIPELINE_CREATE), A.PIPELINE_CREATE, viewer).decision
        == D.DENY
    )
    assert (
        _evaluate(
            command(A.PIPELINE_CREATE),
            A.PIPELINE_CREATE,
            replace(viewer, grant_role="operator"),
        ).decision
        == D.ALLOW
    )


@pytest.mark.parametrize(
    "action",
    [
        A.PIPELINE_UPDATE_METADATA,
        A.PIPELINE_UPDATE_CONFIGURATION,
        A.PIPELINE_PAUSE,
        A.PIPELINE_RESUME,
        A.PIPELINE_TRIGGER_EXECUTION,
        A.PIPELINE_DELETE,
        A.INCIDENT_VIEW_DETAILS,
        A.INCIDENT_ACKNOWLEDGE,
        A.INCIDENT_RESOLVE,
    ],
)
def test_operator_does_not_elevate_deferred_actions(action):
    assert (
        _evaluate(command(action), action, evidence(grant_role="operator")).decision
        == D.DEFERRED
    )


def test_unknown_action_denies_without_evidence():
    request = command("future.workspace.action")
    with (
        Session() as session,
        patch(
            "pipesentinel.identity.workspace_action_services.WorkspaceActionRepository"
        ) as repository,
    ):
        result = assess_workspace_action(session, PRINCIPAL, request)
    assert result.decision == D.DENY
    assert result.reason == R.UNKNOWN_ACTION
    repository.assert_not_called()


def test_request_rejects_untrusted_fields_nil_ids_and_invalid_pagination():
    with pytest.raises(ValidationError):
        Request(
            action=A.VIEW_DETAILS.value,
            organization_id=UUID(int=0),
            workspace_id=WORKSPACE,
        )
    with pytest.raises(ValidationError):
        Request.model_validate(
            {
                "action": A.VIEW_DETAILS.value,
                "organization_id": ORG,
                "workspace_id": WORKSPACE,
                "role": "owner",
            }
        )
    with pytest.raises(ValidationError):
        command(A.PIPELINE_LIST, page_size=101)
    with pytest.raises(ValidationError):
        command(A.PIPELINE_LIST, page_size=0)
    with pytest.raises(ValidationError):
        command(A.PIPELINE_LIST, offset=-1)
    assert (
        _evaluate(
            command(A.VIEW_DETAILS, page_size=10), A.VIEW_DETAILS, evidence()
        ).reason
        == R.INVALID_REQUEST
    )


def test_workspace_detail_projection_is_exact_and_immutable():
    result = _evaluate(command(), A.VIEW_DETAILS, evidence())
    assert result.decision == D.ALLOW
    assert result.operation_available is False
    assert isinstance(result.payload, WorkspaceDetail)
    assert [f.name for f in fields(result.payload)] == [
        "id",
        "name",
        "slug",
        "description",
    ]
    with pytest.raises(FrozenInstanceError):
        result.payload.__setattr__("slug", "changed")
    with pytest.raises(TypeError):
        bool(result)


def test_service_resolves_fresh_evidence_in_one_read_transaction():
    first = evidence(grant_role="viewer")
    with patch(
        "pipesentinel.identity.workspace_action_services.WorkspaceActionRepository",
        autospec=True,
    ) as repository_class:
        repository_class.return_value.resolve.side_effect = [
            _WorkspaceResolution(first),
            _WorkspaceResolution(replace(first, grant_status="revoked")),
        ]
        with Session() as session:
            allowed = assess_workspace_action(session, PRINCIPAL, command())
            denied = assess_workspace_action(session, PRINCIPAL, command())
            assert not session.in_transaction()
            assert not session.new and not session.dirty and not session.deleted
    assert repository_class.return_value.resolve.call_count == 2
    assert allowed.decision == D.ALLOW
    assert denied.decision == D.DENY
    assert denied.reason == R.GRANT_REVOKED


def test_service_rejects_caller_supplied_evidence_and_untrusted_principal():
    with (
        patch(
            "pipesentinel.identity.workspace_action_services.WorkspaceActionRepository",
            autospec=True,
        ) as repository_class,
        Session() as session,
    ):
        forged = command().model_copy(update={"organization_role": "owner"})
        assert (
            assess_workspace_action(session, PRINCIPAL, forged).reason
            == R.INVALID_REQUEST
        )
        assert (
            assess_workspace_action(session, cast(Any, object()), command()).reason
            == R.UNTRUSTED_PRINCIPAL
        )
    repository_class.return_value.resolve.assert_not_called()


def test_service_sanitizes_persistence_errors_and_ambiguous_rows():
    with (
        patch(
            "pipesentinel.identity.workspace_action_services.WorkspaceActionRepository",
            autospec=True,
        ) as repository_class,
        Session() as session,
    ):
        repository_class.return_value.resolve.side_effect = OperationalError(
            "private", {}, Exception("secret")
        )
        with pytest.raises(WorkspaceAssessmentUnavailable) as failure:
            assess_workspace_action(session, PRINCIPAL, command())
        assert str(failure.value) == "workspace_assessment_unavailable"
        assert not session.in_transaction()
        repository_class.return_value.resolve.side_effect = InvalidIdentityState
        assert (
            assess_workspace_action(session, PRINCIPAL, command()).reason
            == R.INVALID_EVIDENCE
        )


@pytest.mark.parametrize(
    "action", [A.VIEW_DETAILS, A.PIPELINE_LIST, A.PIPELINE_VIEW_DETAILS]
)
def test_repository_selects_only_approved_columns_and_scopes_pipeline_queries(action):
    session = MagicMock(spec=Session)
    session.execute.return_value.all.return_value = []
    repository = WorkspaceActionRepository(session)
    request = command(action)
    repository.resolve(PRINCIPAL, request, action)
    common_sql = str(
        session.execute.call_args.args[0].compile(dialect=postgresql.dialect())
    )
    assert common_sql.startswith("SELECT ") and "LIMIT" in common_sql
    for forbidden in ("email", "display_name", "contact_email", "secret_verifier"):
        assert forbidden not in common_sql
    assert session.execute.call_count == 1
    if action in {A.PIPELINE_LIST, A.PIPELINE_VIEW_DETAILS}:
        assert "pipelines.organization_id" in common_sql
        assert "pipelines.workspace_id" in common_sql
        assert "UPDATE " not in common_sql and "DELETE " not in common_sql
    if action == A.PIPELINE_LIST:
        assert "pipelines.description" not in common_sql
        assert "pipelines.is_active" in common_sql
    if action == A.PIPELINE_VIEW_DETAILS:
        assert "pipelines.description" in common_sql


def test_pipeline_service_returns_exact_detail_and_list_projections():
    detail = PipelineDetail(PIPELINE, "external", "name", "slug", "data", None)
    items = (PipelineListItem(PIPELINE, "external", "name", "slug", "data"),)
    with patch(
        "pipesentinel.identity.workspace_action_services.WorkspaceActionRepository",
        autospec=True,
    ) as repository_class:
        repository_class.return_value.resolve.side_effect = [
            _WorkspaceResolution(evidence(), pipeline_detail=detail),
            _WorkspaceResolution(evidence(), pipeline_list=items),
        ]
        with Session() as session:
            detail_result = assess_workspace_action(
                session,
                PRINCIPAL,
                command(A.PIPELINE_VIEW_DETAILS, pipeline_id=PIPELINE),
            )
            list_result = assess_workspace_action(
                session, PRINCIPAL, command(A.PIPELINE_LIST)
            )
    assert detail_result.decision == D.ALLOW and detail_result.payload == detail
    assert list_result.decision == D.ALLOW and list_result.payload == items


def test_repository_builds_pipeline_payload_from_same_evidence_statement():
    detail_values = asdict(evidence()) | {
        "pipeline_id": PIPELINE,
        "pipeline_external_id": "external-1",
        "pipeline_name": "Pipeline One",
        "pipeline_slug": "pipeline-one",
        "pipeline_type": "data",
        "pipeline_description": "detail",
        "pipeline_is_active": True,
    }
    detail_session = MagicMock(spec=Session)
    detail_session.execute.return_value.all.return_value = [
        SimpleNamespace(_mapping=detail_values)
    ]
    detail_resolution = WorkspaceActionRepository(detail_session).resolve(
        PRINCIPAL, command(A.PIPELINE_VIEW_DETAILS), A.PIPELINE_VIEW_DETAILS
    )
    assert detail_resolution is not None
    assert detail_resolution.pipeline_detail == PipelineDetail(
        PIPELINE, "external-1", "Pipeline One", "pipeline-one", "data", "detail"
    )
    assert detail_session.execute.call_count == 1

    list_session = MagicMock(spec=Session)
    list_session.execute.return_value.all.return_value = [
        SimpleNamespace(
            _mapping=asdict(evidence())
            | {
                "pipeline_id": PIPELINE,
                "pipeline_external_id": "external-1",
                "pipeline_name": "Pipeline One",
                "pipeline_slug": "pipeline-one",
                "pipeline_type": "data",
            }
        )
    ]
    list_resolution = WorkspaceActionRepository(list_session).resolve(
        PRINCIPAL, command(A.PIPELINE_LIST), A.PIPELINE_LIST
    )
    assert list_resolution is not None
    assert list_resolution.pipeline_list == (
        PipelineListItem(
            PIPELINE, "external-1", "Pipeline One", "pipeline-one", "data"
        ),
    )
    assert list_session.execute.call_count == 1


def test_repository_rejects_duplicate_pipeline_rows_from_ambiguous_evidence():
    row_values = asdict(evidence()) | {
        "pipeline_id": PIPELINE,
        "pipeline_external_id": "external-1",
        "pipeline_name": "Pipeline One",
        "pipeline_slug": "pipeline-one",
        "pipeline_type": "data",
    }
    session = MagicMock(spec=Session)
    session.execute.return_value.all.return_value = [
        SimpleNamespace(_mapping=row_values),
        SimpleNamespace(_mapping=row_values.copy()),
    ]

    with pytest.raises(InvalidIdentityState):
        WorkspaceActionRepository(session).resolve(
            PRINCIPAL, command(A.PIPELINE_LIST), A.PIPELINE_LIST
        )


def test_pipeline_response_projections_have_exact_fields():
    assert [f.name for f in fields(PipelineDetail)] == [
        "id",
        "external_id",
        "name",
        "slug",
        "pipeline_type",
        "description",
    ]
    assert [f.name for f in fields(PipelineListItem)] == [
        "id",
        "external_id",
        "name",
        "slug",
        "pipeline_type",
    ]


def test_pipeline_page_service_applies_default_and_maximum_bounds_in_query():
    session = MagicMock(spec=Session)
    session.no_autoflush.__enter__ = MagicMock(return_value=None)
    session.no_autoflush.__exit__ = MagicMock(return_value=False)
    session.execute.return_value.all.return_value = []
    repository = WorkspaceActionRepository(session)
    default_request = command(A.PIPELINE_LIST)
    repository.resolve(PRINCIPAL, default_request, A.PIPELINE_LIST)
    compiled = session.execute.call_args.args[0].compile(dialect=postgresql.dialect())
    assert default_request.page_size == 50
    assert 50 in compiled.params.values()
    maximum_request = command(A.PIPELINE_LIST, page_size=100)
    repository.resolve(PRINCIPAL, maximum_request, A.PIPELINE_LIST)
    compiled = session.execute.call_args.args[0].compile(dialect=postgresql.dialect())
    assert 100 in compiled.params.values()
