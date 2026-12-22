"""Public authentication types used by the API and focused tests."""

from pipesentinel.identity.auth_errors import (
    AuthenticationError,
    AuthenticationUnavailable,
)
from pipesentinel.identity.oidc import OIDCKeyProvider
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.token_verifier import AccessTokenVerifier

__all__ = [
    "AccessTokenVerifier",
    "AuthenticationError",
    "AuthenticationUnavailable",
    "OIDCKeyProvider",
    "VerifiedPrincipal",
]
