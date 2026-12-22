"""Identity established by successful OIDC access-token verification."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class VerifiedPrincipal:
    """Provider-independent external identity; contains no authorization state."""

    issuer: str
    subject: str


__all__ = ["VerifiedPrincipal"]
