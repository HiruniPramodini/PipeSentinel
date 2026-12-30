"""Fresh-transaction workspace read assessment services; no writer operations."""

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import InvalidIdentityState
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.services import _require_fresh_session
from pipesentinel.identity.validation import validate_principal
from pipesentinel.identity.workspace_action_policy import (
    _deny,
    _evaluate,
    _WorkspaceAuthorizationEvidence,
)
from pipesentinel.identity.workspace_action_repository import WorkspaceActionRepository
from pipesentinel.identity.workspace_actions import (
    AssessmentDecision,
    WorkspaceAction,
    WorkspaceAssessment,
    WorkspaceAssessmentRequest,
    WorkspaceAssessmentUnavailable,
)
from pipesentinel.identity.workspace_actions import WorkspaceAssessmentReason as Reason


def assess_workspace_action(
    session: Session,
    principal: VerifiedPrincipal,
    request: WorkspaceAssessmentRequest,
) -> WorkspaceAssessment:
    """Resolve fresh trusted rows and assess once; return no reusable authority.

    The service owns a fresh read transaction. A read projection, where present,
    is returned only from that transaction after the exact action is assessed.
    This function does not mutate state and is not wired to an HTTP route.
    """
    try:
        if type(principal) is not VerifiedPrincipal:
            return _deny(Reason.UNTRUSTED_PRINCIPAL)
        validate_principal(principal)
    except InvalidIdentityState:
        return _deny(Reason.UNTRUSTED_PRINCIPAL)
    if type(request) is not WorkspaceAssessmentRequest:
        return _deny(Reason.INVALID_REQUEST)
    if (
        set(request.__dict__) - set(WorkspaceAssessmentRequest.model_fields)
        or request.__pydantic_extra__
    ):
        return _deny(Reason.INVALID_REQUEST)
    try:
        command = WorkspaceAssessmentRequest.model_validate(
            request.model_dump(warnings=False, exclude_unset=True)
        )
    except ValidationError:
        return _deny(Reason.INVALID_REQUEST)
    try:
        action = WorkspaceAction(command.action)
    except ValueError:
        return _deny(Reason.UNKNOWN_ACTION)
    _require_fresh_session(session)

    try:
        with session.begin():
            repository = WorkspaceActionRepository(session)
            resolution = repository.resolve(principal, command, action)
            evidence = resolution.evidence if resolution is not None else None
            result = _evaluate(command, action, evidence)
            if result.decision != AssessmentDecision.ALLOW:
                return result
            if action == WorkspaceAction.PIPELINE_VIEW_DETAILS:
                if (
                    resolution is None
                    or type(evidence) is not _WorkspaceAuthorizationEvidence
                ):
                    return _deny(Reason.INVALID_EVIDENCE)
                if resolution.pipeline_inactive:
                    return _deny(Reason.PIPELINE_INACTIVE)
                if resolution.pipeline_detail is None:
                    return _deny(Reason.PIPELINE_UNAVAILABLE)
                return WorkspaceAssessment(
                    AssessmentDecision.ALLOW,
                    Reason.ELIGIBLE,
                    payload=resolution.pipeline_detail,
                )
            if action == WorkspaceAction.PIPELINE_LIST:
                if (
                    resolution is None
                    or type(evidence) is not _WorkspaceAuthorizationEvidence
                ):
                    return _deny(Reason.INVALID_EVIDENCE)
                if resolution.pipeline_list is None:
                    return _deny(Reason.INVALID_EVIDENCE)
                return WorkspaceAssessment(
                    AssessmentDecision.ALLOW,
                    Reason.ELIGIBLE,
                    payload=resolution.pipeline_list,
                )
            return result
    except InvalidIdentityState:
        return _deny(Reason.INVALID_EVIDENCE)
    except SQLAlchemyError:
        raise WorkspaceAssessmentUnavailable from None


__all__ = ["assess_workspace_action"]
