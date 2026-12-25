"""Resolve/provision internal accounts; never grant organization access."""

import unicodedata
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import (
    AccountNotProvisioned,
    AccountProvisioningUnavailable,
    AccountUnavailable,
    IdentityResolutionUnavailable,
    InvalidAccountProfile,
    InvalidIdentityState,
    ProvisioningDenied,
)
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.provisioning_policy import ProvisioningPolicy
from pipesentinel.identity.repository import IdentityAccountRecord, IdentityRepository
from pipesentinel.identity.validation import validate_principal

_MAX_PROVISIONING_ATTEMPTS = 3


@dataclass(frozen=True, slots=True)
class ResolvedAccount:
    """An account active at lookup time; carries no tenant or permission grant."""

    user_id: UUID


@dataclass(frozen=True, slots=True)
class ProvisionedAccount:
    """Returned only after successful transaction exit; no tenant/role grant."""

    user_id: UUID
    created: bool


def _require_fresh_session(session: Session) -> None:
    if session.in_transaction() or session.new or session.dirty or session.deleted:
        raise InvalidIdentityState


def _active_account(record: IdentityAccountRecord) -> ResolvedAccount:
    if (
        not isinstance(record.user_id, UUID)
        or not isinstance(record.mapped_user_id, UUID)
        or record.user_id != record.mapped_user_id
        or record.status not in {"active", "suspended", "archived"}
    ):
        raise InvalidIdentityState
    if record.status != "active":
        raise AccountUnavailable
    return ResolvedAccount(user_id=record.user_id)


def resolve_account(session: Session, principal: VerifiedPrincipal) -> ResolvedAccount:
    """Own one fresh transaction and resolve exactly one active internal account.

    Call only after token verification, using a fresh request-scoped Session. Never
    reuse this result as a cached authorization decision. Mutating services must
    eventually resolve/recheck account state inside their own transaction instead.
    No API dependency/route is wired to this function in the first slice.
    """
    validate_principal(principal)
    # Do not accidentally commit an enclosing transaction or pending ORM writes.
    _require_fresh_session(session)
    try:
        with session.begin():
            record = IdentityRepository(session).find_account(
                principal.issuer, principal.subject
            )
            if record is None:
                raise AccountNotProvisioned
            account = _active_account(record)
    except SQLAlchemyError:
        raise IdentityResolutionUnavailable from None
    return account


def _validated_display_name(display_name: str) -> str:
    if not isinstance(display_name, str):
        raise InvalidAccountProfile
    # Bound work before normalization; reject hidden/control characters even at edges.
    if len(display_name) > 150 or any(
        unicodedata.category(character).startswith("C") for character in display_name
    ):
        raise InvalidAccountProfile
    normalized = display_name.strip()
    if not normalized:
        raise InvalidAccountProfile
    return normalized


def _identity_unique_conflict(error: IntegrityError) -> bool:
    """Inspect structured Psycopg diagnostics, never parse database error text."""
    original = error.orig
    diagnostic = getattr(original, "diag", None)
    return (
        getattr(original, "sqlstate", None) == "23505"
        and getattr(diagnostic, "constraint_name", None)
        == "uq_user_identities_issuer_subject"
        and getattr(diagnostic, "schema_name", None) == "app"
        and getattr(diagnostic, "table_name", None) == "user_identities"
    )


def provision_account(
    session: Session,
    principal: VerifiedPrincipal,
    display_name: str,
    *,
    policy: ProvisioningPolicy | None = None,
) -> ProvisionedAccount:
    """Explicit, policy-gated account creation with bounded whole-transaction retry.

    Caller supplies a fresh session and a trusted, server-owned admission policy.
    A verified token alone is insufficient. The identity key is the idempotency key:
    an admitted retry returns the existing active account without profile/status edits.
    A losing insertion rolls back its user before re-reading the winning identity.
    SQL errors (including ambiguous commit outcomes) deny safely; a later caller retry
    may resolve an already committed result. No HTTP, linking, membership or grants.
    """
    validate_principal(principal)
    if not isinstance(policy, ProvisioningPolicy):
        raise ProvisioningDenied
    policy.require_eligible(principal)
    name = _validated_display_name(display_name)
    _require_fresh_session(session)
    for _attempt in range(_MAX_PROVISIONING_ATTEMPTS):
        try:
            with session.begin():
                repository = IdentityRepository(session)
                record = repository.find_account(principal.issuer, principal.subject)
                if record is not None:
                    account = _active_account(record)
                    result = ProvisionedAccount(account.user_id, created=False)
                else:
                    user_id = repository.create_user(name)
                    repository.insert_identity(
                        user_id, principal.issuer, principal.subject
                    )
                    result = ProvisionedAccount(user_id, created=True)
            return result
        except IntegrityError as error:
            # The context has already rolled back the WHOLE transaction here.
            if not _identity_unique_conflict(error):
                raise AccountProvisioningUnavailable from None
        except SQLAlchemyError:
            raise AccountProvisioningUnavailable from None
    raise AccountProvisioningUnavailable
