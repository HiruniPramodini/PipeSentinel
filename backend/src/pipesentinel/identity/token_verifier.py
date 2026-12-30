"""Strict OIDC access-token signature and claim verification."""

from typing import Any, Protocol

import jwt
from jwt import InvalidTokenError

from pipesentinel.identity.auth_errors import AuthenticationError
from pipesentinel.identity.principal import VerifiedPrincipal

_ALLOWED_ALGORITHMS = ("RS256",)
_MAX_TOKEN_LENGTH = 16_384


class SigningKeyProvider(Protocol):
    def get_signing_key(self, key_id: str) -> Any: ...


class AccessTokenVerifier:
    """Verify RS256 tokens against configured issuer, audience and trusted JWKS."""

    def __init__(
        self, issuer: str, audience: str, key_provider: SigningKeyProvider
    ) -> None:
        self.issuer = issuer
        self.audience = audience
        self.key_provider = key_provider

    def verify(self, token: str) -> VerifiedPrincipal:
        if not token or len(token) > _MAX_TOKEN_LENGTH:
            raise AuthenticationError
        try:
            header = jwt.get_unverified_header(token)
        except InvalidTokenError:
            raise AuthenticationError from None
        token_type = header.get("typ")
        if (
            not isinstance(token_type, str)
            or token_type.lower() not in {"at+jwt", "application/at+jwt"}
            or "crit" in header
            or header.get("b64") is False
            or header.get("alg") not in _ALLOWED_ALGORITHMS
        ):
            raise AuthenticationError
        key_id = header.get("kid")
        if not isinstance(key_id, str) or not key_id or len(key_id) > 128:
            raise AuthenticationError
        key = self.key_provider.get_signing_key(key_id)
        try:
            claims = jwt.decode(
                token,
                key,
                algorithms=list(_ALLOWED_ALGORITHMS),
                issuer=self.issuer,
                audience=self.audience,
                options={
                    "require": [
                        "exp",
                        "iss",
                        "aud",
                        "sub",
                        "iat",
                        "jti",
                        "client_id",
                    ]
                },
            )
        except InvalidTokenError:
            raise AuthenticationError from None
        subject = claims.get("sub")
        if not isinstance(subject, str) or not _valid_identifier(subject):
            raise AuthenticationError
        if not _valid_identifier(claims.get("client_id")):
            raise AuthenticationError
        if not _valid_identifier(claims.get("jti")):
            raise AuthenticationError
        return VerifiedPrincipal(issuer=self.issuer, subject=subject)


def _valid_identifier(value: object) -> bool:
    return (
        isinstance(value, str)
        and bool(value.strip())
        and len(value) <= 255
        and value.isascii()
        and all(ord(character) >= 32 and ord(character) != 127 for character in value)
    )


__all__ = ["AccessTokenVerifier", "SigningKeyProvider"]
