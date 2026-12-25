"""Shared structural checks; never a substitute for token verification."""

from pipesentinel.identity.errors import InvalidIdentityState
from pipesentinel.identity.principal import VerifiedPrincipal


def validate_principal(principal: VerifiedPrincipal) -> None:
    if not isinstance(principal, VerifiedPrincipal):
        raise InvalidIdentityState
    issuer, subject = principal.issuer, principal.subject
    if (
        not isinstance(issuer, str)
        or not issuer.strip()
        or any(ord(character) < 32 or ord(character) == 127 for character in issuer)
        or not isinstance(subject, str)
        or not subject.strip()
        or len(subject) > 255
        or not subject.isascii()
        or any(ord(character) < 32 or ord(character) == 127 for character in subject)
    ):
        raise InvalidIdentityState
