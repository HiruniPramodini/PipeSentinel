"""Atomic initial ownership and actor-scoped retry receipts; no management API."""

from dataclasses import dataclass
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import (
    AccountNotProvisioned,
    InvalidIdentityState,
    InvalidOrganizationRequest,
    OrganizationConflict,
    OrganizationIdempotencyConflict,
    OrganizationProvisioningDenied,
    OrganizationProvisioningUnavailable,
    OrganizationUnavailable,
)
from pipesentinel.identity.organization_policy import OrganizationProvisioningPolicy
from pipesentinel.identity.organization_repository import OrganizationRepository
from pipesentinel.identity.organization_schemas import OrganizationProvisionRequest
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.repository import IdentityRepository
from pipesentinel.identity.services import _active_account, _require_fresh_session
from pipesentinel.identity.validation import validate_principal


@dataclass(frozen=True, slots=True)
class ProvisionedOrganization:
    organization_id: UUID
    owner_membership_id: UUID
    owner_user_id: UUID
    created: bool


def provision_organization(
    session: Session,
    principal: VerifiedPrincipal,
    request: OrganizationProvisionRequest,
    *,
    policy: OrganizationProvisioningPolicy | None = None,
) -> ProvisionedOrganization:
    validate_principal(principal)
    if (
        not isinstance(policy, OrganizationProvisioningPolicy)
        or not policy.allowed_user_ids
    ):
        raise OrganizationProvisioningDenied
    if not isinstance(request, OrganizationProvisionRequest):
        raise InvalidOrganizationRequest
    try:
        # Revalidate copies/model_construct rather than trusting a typed Python object.
        command = OrganizationProvisionRequest.model_validate(
            request.model_dump(warnings=False)
        )
    except ValidationError:
        raise InvalidOrganizationRequest from None
    _require_fresh_session(session)
    for _attempt in range(3):
        try:
            with session.begin():
                record = IdentityRepository(session).find_account(
                    principal.issuer, principal.subject
                )
                if record is None:
                    raise AccountNotProvisioned
                actor = _active_account(record)
                policy.require_eligible(actor.user_id)
                repository = OrganizationRepository(session)
                locked_actor = _active_account(repository.lock_actor(actor.user_id))
                if locked_actor.user_id != actor.user_id:
                    raise InvalidIdentityState
                existing = repository.find_request(actor.user_id, command.request_key)
                if existing:
                    if (existing.name, existing.slug) != (command.name, command.slug):
                        raise OrganizationIdempotencyConflict
                    if (
                        not isinstance(existing.organization_id, UUID)
                        or not isinstance(existing.membership_id, UUID)
                        or existing.member_user_id != actor.user_id
                        or existing.organization_status != "active"
                        or existing.membership_role != "owner"
                        or existing.membership_status != "active"
                    ):
                        raise OrganizationUnavailable
                    result = ProvisionedOrganization(
                        existing.organization_id,
                        existing.membership_id,
                        actor.user_id,
                        False,
                    )
                else:
                    organization_id = repository.create_organization(command)
                    if not isinstance(organization_id, UUID):
                        raise InvalidIdentityState
                    membership_id = repository.create_initial_owner(
                        organization_id, actor.user_id
                    )
                    if not isinstance(membership_id, UUID):
                        raise InvalidIdentityState
                    repository.record_request(actor.user_id, organization_id, command)
                    result = ProvisionedOrganization(
                        organization_id, membership_id, actor.user_id, True
                    )
            return result
        except IntegrityError as error:
            diagnostic = getattr(error.orig, "diag", None)
            if (
                getattr(error.orig, "sqlstate", None) != "23505"
                or getattr(diagnostic, "schema_name", None) != "app"
            ):
                raise OrganizationProvisioningUnavailable from None
            table = getattr(diagnostic, "table_name", None)
            constraint = getattr(diagnostic, "constraint_name", None)
            if table == "organizations" and constraint in {
                "uq_organizations_slug",
                "pk_organizations",
            }:
                raise OrganizationConflict from None
            if not (
                table == "organization_provisioning_requests"
                and constraint == "uq_org_provisioning_actor_key"
            ):
                raise OrganizationProvisioningUnavailable from None
        except SQLAlchemyError:
            raise OrganizationProvisioningUnavailable from None
    raise OrganizationProvisioningUnavailable
