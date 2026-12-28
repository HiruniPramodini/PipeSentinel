"""Pure private policy evaluator. Public callers use the resolver-backed service."""

from uuid import UUID

from pipesentinel.identity.organization_actions import (
    MEMBERSHIP_TARGET_ACTIONS,
    OrganizationAssessmentRequest,
    _OrganizationEvidence,
)
from pipesentinel.identity.organization_actions import AssessmentDecision as Decision
from pipesentinel.identity.organization_actions import AssessmentReason as Reason
from pipesentinel.identity.organization_actions import OrganizationAction as Action
from pipesentinel.identity.organization_actions import (
    OrganizationAssessment as Assessment,
)

_ROLES = frozenset({"owner", "admin", "member"})
_ACCOUNT_STATES = frozenset({"active", "suspended", "archived"})
_MEMBER_STATES = frozenset({"active", "suspended", "revoked"})
_WORKSPACE_DATA = frozenset(
    {
        Action.PIPELINE_READ,
        Action.PIPELINE_MUTATE,
        Action.INCIDENT_READ,
        Action.INCIDENT_MUTATE,
    }
)


def _deny(reason: Reason) -> Assessment:
    return Assessment(Decision.DENY, reason)


def _request_shape(
    command: OrganizationAssessmentRequest, action: Action
) -> Reason | None:
    if action == Action.METADATA_UPDATE:
        if command.changed_fields != frozenset({"name"}):
            return Reason.PROTECTED_FIELDS
    elif command.changed_fields:
        return Reason.INVALID_REQUEST
    if action in MEMBERSHIP_TARGET_ACTIONS:
        if command.target_membership_id is None or command.target_user_id is not None:
            return Reason.TARGET_UNAVAILABLE
    elif action == Action.MEMBER_ADD:
        if command.target_user_id is None or command.target_membership_id is not None:
            return Reason.TARGET_UNAVAILABLE
    elif command.target_user_id is not None or command.target_membership_id is not None:
        return Reason.INVALID_REQUEST
    expected_role = {
        Action.MEMBER_ADD: "member",
        Action.ADMIN_PROMOTE: "admin",
        Action.ADMIN_DEMOTE: "member",
        Action.OWNER_ADD: "owner",
    }.get(action)
    if action == Action.SELF_ROLE_CHANGE:
        if command.requested_role not in _ROLES:
            return Reason.INVALID_REQUEST
    elif command.requested_role is not None and command.requested_role != expected_role:
        return Reason.INVALID_REQUEST
    return None


def _evaluate(
    command: OrganizationAssessmentRequest,
    action: Action,
    evidence: _OrganizationEvidence | None,
) -> Assessment:
    """Internal trusted-code boundary, not an API for caller-created role contexts."""
    if type(command) is not OrganizationAssessmentRequest:
        return _deny(Reason.INVALID_REQUEST)
    if type(action) is not Action:
        return _deny(Reason.UNKNOWN_ACTION)
    if command.action != action.value:
        return _deny(Reason.INVALID_REQUEST)
    invalid = _request_shape(command, action)
    if invalid is not None:
        return _deny(invalid)
    if evidence is None:
        return _deny(Reason.ACCOUNT_MISSING)
    if type(evidence) is not _OrganizationEvidence:
        return _deny(Reason.INVALID_EVIDENCE)
    e = evidence
    if (
        not isinstance(e.actor_user_id, UUID)
        or e.mapped_user_id != e.actor_user_id
        or not isinstance(e.actor_status, str)
        or e.actor_status not in _ACCOUNT_STATES
    ):
        return _deny(Reason.INVALID_EVIDENCE)
    if e.actor_status != "active":
        return _deny(Reason.ACTOR_INACTIVE)
    if e.organization_id is None:
        return _deny(Reason.ORGANIZATION_MISSING)
    if (
        e.organization_id != command.organization_id
        or not isinstance(e.organization_status, str)
        or e.organization_status not in _ACCOUNT_STATES
    ):
        return _deny(Reason.INVALID_EVIDENCE)
    if e.organization_status != "active":
        return _deny(Reason.ORGANIZATION_INACTIVE)
    if e.actor_membership_id is None:
        return _deny(Reason.MEMBERSHIP_MISSING)
    if (
        not isinstance(e.actor_membership_id, UUID)
        or e.actor_member_user_id != e.actor_user_id
        or e.actor_member_org_id != e.organization_id
        or not isinstance(e.actor_role, str)
        or e.actor_role not in _ROLES
        or not isinstance(e.actor_member_status, str)
        or e.actor_member_status not in _MEMBER_STATES
    ):
        return _deny(Reason.INVALID_EVIDENCE)
    if e.actor_member_status != "active":
        return _deny(Reason.MEMBERSHIP_INACTIVE)
    if action in MEMBERSHIP_TARGET_ACTIONS:
        if (
            e.target_membership_id != command.target_membership_id
            or e.target_org_id != e.organization_id
            or not isinstance(e.target_user_id, UUID)
            or e.target_member_user_id != e.target_user_id
            or not isinstance(e.target_role, str)
            or e.target_role not in _ROLES
            or not isinstance(e.target_member_status, str)
            or e.target_member_status not in _MEMBER_STATES
            or not isinstance(e.target_user_status, str)
            or e.target_user_status not in _ACCOUNT_STATES
        ):
            return _deny(Reason.TARGET_UNAVAILABLE)
        if e.target_user_id == e.actor_user_id and (
            e.target_membership_id != e.actor_membership_id
            or e.target_role != e.actor_role
            or e.target_member_status != e.actor_member_status
            or e.target_user_status != e.actor_status
        ):
            return _deny(Reason.INVALID_EVIDENCE)
        if action in {
            Action.MEMBER_REMOVE,
            Action.ADMIN_PROMOTE,
            Action.ADMIN_DEMOTE,
            Action.ADMIN_REMOVE,
        }:
            if e.target_member_status != "active" or e.target_user_status != "active":
                return _deny(Reason.TARGET_INACTIVE)
            if e.actor_user_id == e.target_user_id:
                return _deny(Reason.SELF_ACTION_DENIED)
    if action in {Action.METADATA_READ, Action.DIRECTORY_READ}:
        return Assessment(Decision.ALLOW, Reason.ELIGIBLE)
    if action == Action.METADATA_UPDATE:
        eligible = e.actor_role in {"owner", "admin"}
    elif action == Action.MEMBER_ADD:
        if (
            e.target_user_id != command.target_user_id
            or not isinstance(e.target_user_id, UUID)
            or e.candidate_membership_id is not None
            or not isinstance(e.target_user_status, str)
            or e.target_user_status not in _ACCOUNT_STATES
        ):
            return _deny(Reason.TARGET_UNAVAILABLE)
        if e.target_user_status != "active":
            return _deny(Reason.TARGET_INACTIVE)
        if e.target_user_id == e.actor_user_id:
            return _deny(Reason.SELF_ACTION_DENIED)
        eligible = e.actor_role in {"owner", "admin"}
    elif action == Action.MEMBER_REMOVE:
        eligible = e.actor_role in {"owner", "admin"} and e.target_role == "member"
    elif action == Action.ADMIN_PROMOTE:
        eligible = e.actor_role == "owner" and e.target_role == "member"
    elif action in {Action.ADMIN_DEMOTE, Action.ADMIN_REMOVE}:
        eligible = e.actor_role == "owner" and e.target_role == "admin"
    elif action in {Action.SELF_LEAVE, Action.SELF_ROLE_CHANGE}:
        if e.target_user_id != e.actor_user_id:
            return _deny(Reason.SELF_ACTION_DENIED)
        if action == Action.SELF_ROLE_CHANGE:
            rank = {"member": 0, "admin": 1, "owner": 2}
            if rank[command.requested_role or "member"] > rank[e.actor_role]:
                return _deny(Reason.SELF_ACTION_DENIED)
        return Assessment(Decision.DEFERRED, Reason.WORKFLOW_DEFERRED)
    elif action in {
        Action.OWNER_ADD,
        Action.OWNER_CHANGE,
        Action.OWNERSHIP_TRANSFER,
        Action.ORGANIZATION_DELETE,
    }:
        if e.actor_role != "owner":
            return _deny(Reason.ROLE_DENIED)
        if action == Action.OWNER_CHANGE and e.target_role != "owner":
            return _deny(Reason.TARGET_UNAVAILABLE)
        return Assessment(Decision.DEFERRED, Reason.WORKFLOW_DEFERRED)
    elif action in {
        Action.MEMBERSHIP_LIFECYCLE,
        Action.WORKSPACE_CREATE,
        Action.WORKSPACE_GRANT_MANAGE,
        Action.WORKSPACE_SELF_GRANT,
        Action.PRODUCER_CREDENTIAL_MANAGE,
    }:
        if e.actor_role not in {"owner", "admin"}:
            return _deny(Reason.ROLE_DENIED)
        if (
            action == Action.MEMBERSHIP_LIFECYCLE
            and e.target_role in {"owner", "admin"}
            and e.actor_role != "owner"
        ):
            return _deny(Reason.ROLE_DENIED)
        return Assessment(Decision.DEFERRED, Reason.WORKFLOW_DEFERRED)
    elif action in {Action.ACCOUNT_STATUS, Action.IDENTITY_LINK}:
        return Assessment(Decision.DEFERRED, Reason.WORKFLOW_DEFERRED)
    elif action in _WORKSPACE_DATA:
        # Workspace evidence is not readable under current grants. Never query it
        # as migrator, accept a client flag, or infer it from an organization role.
        return _deny(Reason.WORKSPACE_EVIDENCE_UNAVAILABLE)
    elif action == Action.OBSERVATIONS_SUBMIT:
        return _deny(Reason.PRINCIPAL_KIND_DENIED)
    else:
        return _deny(Reason.UNKNOWN_ACTION)
    return (
        Assessment(Decision.ALLOW, Reason.ELIGIBLE)
        if eligible
        else _deny(Reason.ROLE_DENIED)
    )
