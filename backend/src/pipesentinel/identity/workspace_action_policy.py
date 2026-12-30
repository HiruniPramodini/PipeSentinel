"""Pure fail-closed workspace action policy."""

from dataclasses import dataclass
from uuid import UUID

from pipesentinel.identity.organization_actions import AssessmentDecision as Decision
from pipesentinel.identity.workspace_actions import (
    PIPELINE_TARGET_ACTIONS,
    WorkspaceAction,
    WorkspaceAssessment,
    WorkspaceAssessmentRequest,
    WorkspaceDetail,
)
from pipesentinel.identity.workspace_actions import WorkspaceAssessmentReason as Reason

_ACCOUNT_STATES = frozenset({"active", "suspended", "archived"})
_ORGANIZATION_ROLES = frozenset({"owner", "admin", "member"})
_MEMBERSHIP_STATES = frozenset({"active", "suspended", "revoked"})
_GRANT_ROLES = frozenset({"viewer", "operator"})


@dataclass(frozen=True, slots=True)
class _WorkspaceAuthorizationEvidence:
    mapped_user_id: UUID | None
    user_id: UUID | None
    user_status: str | None
    organization_id: UUID | None
    organization_status: str | None
    organization_membership_id: UUID | None
    membership_organization_id: UUID | None
    membership_user_id: UUID | None
    organization_role: str | None
    membership_status: str | None
    workspace_id: UUID | None
    workspace_organization_id: UUID | None
    workspace_is_active: bool | None
    workspace_name: str | None
    workspace_slug: str | None
    workspace_description: str | None
    grant_organization_id: UUID | None
    grant_workspace_id: UUID | None
    grant_organization_membership_id: UUID | None
    grant_role: str | None
    grant_status: str | None


def _deny(reason: Reason) -> WorkspaceAssessment:
    return WorkspaceAssessment(Decision.DENY, reason)


def _request_shape(
    request: WorkspaceAssessmentRequest, action: WorkspaceAction
) -> Reason | None:
    if (
        type(request) is not WorkspaceAssessmentRequest
        or request.action != action.value
    ):
        return Reason.INVALID_REQUEST
    if action in PIPELINE_TARGET_ACTIONS:
        if request.pipeline_id is None:
            return Reason.INVALID_REQUEST
    elif request.pipeline_id is not None:
        return Reason.INVALID_REQUEST
    if action == WorkspaceAction.PIPELINE_LIST:
        return None
    if {"page_size", "offset"} & request.model_fields_set:
        return Reason.INVALID_REQUEST
    return None


def _evaluate(
    request: WorkspaceAssessmentRequest,
    action: WorkspaceAction,
    evidence: _WorkspaceAuthorizationEvidence | None,
) -> WorkspaceAssessment:
    """Only trusted resolver-backed service code may pass evidence here."""
    if (
        type(request) is not WorkspaceAssessmentRequest
        or type(action) is not WorkspaceAction
    ):
        return _deny(Reason.INVALID_REQUEST)
    shape_error = _request_shape(request, action)
    if shape_error is not None:
        return _deny(shape_error)
    if evidence is None:
        return _deny(Reason.ACCOUNT_MISSING)
    if type(evidence) is not _WorkspaceAuthorizationEvidence:
        return _deny(Reason.INVALID_EVIDENCE)
    e = evidence

    if (
        not isinstance(e.user_id, UUID)
        or not isinstance(e.mapped_user_id, UUID)
        or e.mapped_user_id != e.user_id
    ):
        return _deny(Reason.INVALID_EVIDENCE)
    if not isinstance(e.user_status, str) or e.user_status not in _ACCOUNT_STATES:
        return _deny(Reason.INVALID_EVIDENCE)
    if e.user_status != "active":
        return _deny(Reason.ACTOR_INACTIVE)
    if e.organization_id is None:
        return _deny(Reason.ORGANIZATION_MISSING)
    if e.organization_id != request.organization_id:
        return _deny(Reason.INVALID_EVIDENCE)
    if (
        not isinstance(e.organization_status, str)
        or e.organization_status not in _ACCOUNT_STATES
    ):
        return _deny(Reason.INVALID_EVIDENCE)
    if e.organization_status != "active":
        return _deny(Reason.ORGANIZATION_INACTIVE)
    if not isinstance(e.organization_membership_id, UUID):
        return _deny(Reason.MEMBERSHIP_MISSING)
    if (
        not isinstance(e.membership_organization_id, UUID)
        or not isinstance(e.membership_user_id, UUID)
        or e.membership_organization_id != e.organization_id
        or e.membership_user_id != e.user_id
        or not isinstance(e.organization_role, str)
        or e.organization_role not in _ORGANIZATION_ROLES
        or not isinstance(e.membership_status, str)
        or e.membership_status not in _MEMBERSHIP_STATES
    ):
        return _deny(Reason.INVALID_EVIDENCE)
    if e.membership_status != "active":
        return _deny(Reason.MEMBERSHIP_INACTIVE)
    if not isinstance(e.workspace_id, UUID):
        return _deny(Reason.WORKSPACE_MISSING)
    if (
        not isinstance(e.workspace_organization_id, UUID)
        or e.workspace_id != request.workspace_id
        or e.workspace_organization_id != e.organization_id
        or not isinstance(e.workspace_is_active, bool)
    ):
        return _deny(Reason.INVALID_EVIDENCE)
    if not e.workspace_is_active:
        return _deny(Reason.WORKSPACE_INACTIVE)
    if e.grant_organization_id is None:
        return _deny(Reason.GRANT_MISSING)
    if (
        not isinstance(e.grant_organization_id, UUID)
        or not isinstance(e.grant_workspace_id, UUID)
        or not isinstance(e.grant_organization_membership_id, UUID)
        or e.grant_organization_id != e.organization_id
        or e.grant_workspace_id != e.workspace_id
        or e.grant_organization_membership_id != e.organization_membership_id
    ):
        return _deny(Reason.INVALID_EVIDENCE)
    if not isinstance(e.grant_status, str) or e.grant_status not in {
        "active",
        "revoked",
    }:
        return _deny(Reason.INVALID_EVIDENCE)
    if e.grant_status != "active":
        return _deny(Reason.GRANT_REVOKED)
    if not isinstance(e.grant_role, str) or e.grant_role not in _GRANT_ROLES:
        return _deny(Reason.INVALID_EVIDENCE)

    if action in {
        WorkspaceAction.VIEW_DETAILS,
        WorkspaceAction.PIPELINE_LIST,
        WorkspaceAction.PIPELINE_VIEW_DETAILS,
    }:
        if action == WorkspaceAction.VIEW_DETAILS:
            if (
                not isinstance(e.workspace_name, str)
                or not e.workspace_name
                or not isinstance(e.workspace_slug, str)
                or not e.workspace_slug
                or (
                    e.workspace_description is not None
                    and not isinstance(e.workspace_description, str)
                )
            ):
                return _deny(Reason.INVALID_EVIDENCE)
            return WorkspaceAssessment(
                Decision.ALLOW,
                Reason.ELIGIBLE,
                payload=WorkspaceDetail(
                    id=e.workspace_id,
                    name=e.workspace_name,
                    slug=e.workspace_slug,
                    description=e.workspace_description,
                ),
            )
        return WorkspaceAssessment(Decision.ALLOW, Reason.ELIGIBLE)
    if action == WorkspaceAction.PIPELINE_CREATE:
        return (
            WorkspaceAssessment(Decision.ALLOW, Reason.ELIGIBLE)
            if e.grant_role == "operator"
            else _deny(Reason.GRANT_ROLE_DENIED)
        )
    return WorkspaceAssessment(Decision.DEFERRED, Reason.WORKFLOW_DEFERRED)


__all__ = ["_WorkspaceAuthorizationEvidence", "_evaluate"]
