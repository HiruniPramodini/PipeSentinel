"""Request-scoped infrastructure; services own explicit transactions."""

from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from pipesentinel.identity.authentication import (
    AccessTokenVerifier,
    AuthenticationError,
    AuthenticationUnavailable,
    OIDCKeyProvider,
    VerifiedPrincipal,
)
from pipesentinel.platform.config import Settings

bearer_scheme = HTTPBearer(auto_error=False)


def build_token_verifier(settings: Settings) -> AccessTokenVerifier | None:
    """Build the configured verifier without contacting the provider at startup."""
    if settings.oidc_issuer is None or settings.oidc_audience is None:
        return None
    provider = OIDCKeyProvider(
        issuer=settings.oidc_issuer,
        cache_seconds=settings.oidc_jwks_cache_seconds,
        timeout_seconds=settings.oidc_http_timeout_seconds,
        refresh_cooldown_seconds=settings.oidc_jwks_refresh_cooldown_seconds,
    )
    return AccessTokenVerifier(
        issuer=settings.oidc_issuer,
        audience=settings.oidc_audience,
        key_provider=provider,
    )


def get_current_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> VerifiedPrincipal:
    """Authenticate a bearer access token and return a provider-neutral identity."""
    verifier = getattr(request.app.state, "token_verifier", None)
    if verifier is None:
        raise AuthenticationUnavailable
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError(code="authentication_required")
    return verifier.verify(credentials.credentials)


def get_session(request: Request) -> Iterator[Session]:
    """Close on every exit; closing rolls back any uncommitted transaction.

    Services use ``with session.begin():`` before their first query/write.
    Successful requests are never implicitly committed by this dependency.
    Phase 03 must establish trusted tenant context inside every transaction.
    """
    factory = cast(sessionmaker[Session], request.app.state.session_factory)
    with factory() as session:
        yield session
