"""Public assessment entry: resolve fresh evidence, assess, discard it; no effects."""

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import InvalidIdentityState
from pipesentinel.identity.organization_action_policy import (
    _deny,
    _evaluate,
    _request_shape,
)
from pipesentinel.identity.organization_action_repository import (
    OrganizationActionRepository,
)
from pipesentinel.identity.organization_actions import (
    AssessmentReason,
    OrganizationAction,
    OrganizationAssessment,
    OrganizationAssessmentRequest,
    OrganizationAssessmentUnavailable,
)
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.services import _require_fresh_session
from pipesentinel.identity.validation import validate_principal


def assess_organization_action(
    session: Session,
    principal: VerifiedPrincipal,
    request: OrganizationAssessmentRequest,
) -> OrganizationAssessment:
    """Only trusted verifier composition may supply principal; no evidence argument.

    Return eligibility only, never resource data, an executable command or a context
    to authorize another transaction. Types are not cryptographic principal proof.
    Missing/foreign/inactive state remains internal; future HTTP adapters must not
    serialize reason codes or persistence evidence.
    """
    try:
        if type(principal) is not VerifiedPrincipal:
            return _deny(AssessmentReason.UNTRUSTED_PRINCIPAL)
        validate_principal(principal)
    except InvalidIdentityState:
        return _deny(AssessmentReason.UNTRUSTED_PRINCIPAL)
    if type(request) is not OrganizationAssessmentRequest:
        return _deny(AssessmentReason.INVALID_REQUEST)
    # model_copy/model_construct bypass ordinary Pydantic input validation. Do not
    # silently discard injected non-contract fields when revalidating the dump.
    if (
        set(request.__dict__) - set(OrganizationAssessmentRequest.model_fields)
        or request.__pydantic_extra__
    ):
        return _deny(AssessmentReason.INVALID_REQUEST)
    try:
        command = OrganizationAssessmentRequest.model_validate(
            request.model_dump(warnings=False)
        )
    except ValidationError:
        return _deny(AssessmentReason.INVALID_REQUEST)
    try:
        action = OrganizationAction(command.action)
    except ValueError:
        return _deny(AssessmentReason.UNKNOWN_ACTION)
    invalid = _request_shape(command, action)
    if invalid is not None:
        return _deny(invalid)
    _require_fresh_session(session)
    try:
        with session.begin():
            evidence = OrganizationActionRepository(session).resolve(
                principal, command, action
            )
            result = _evaluate(command, action, evidence)
    except InvalidIdentityState:
        return _deny(AssessmentReason.INVALID_EVIDENCE)
    except SQLAlchemyError:
        raise OrganizationAssessmentUnavailable from None
    return result
