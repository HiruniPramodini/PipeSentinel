"""Application composition and process/database health contracts."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, cast

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from pipesentinel.api.dependencies import (
    build_token_verifier,
    get_current_principal,
)
from pipesentinel.identity.authentication import (
    AccessTokenVerifier,
    AuthenticationError,
    AuthenticationUnavailable,
    VerifiedPrincipal,
)
from pipesentinel.platform.config import Settings, get_settings
from pipesentinel.platform.database.engine import build_engine
from pipesentinel.platform.database.session import build_session_factory


def create_app(
    settings: Settings | None = None,
    token_verifier: AccessTokenVerifier | None = None,
) -> FastAPI:
    """Build an app without settings loading or network access until lifespan."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        configured = settings if settings is not None else get_settings()
        engine = build_engine(configured)
        try:
            application.state.engine = engine
            application.state.session_factory = build_session_factory(engine)
            application.state.token_verifier = (
                token_verifier
                if token_verifier is not None
                else build_token_verifier(configured)
            )
            yield
        finally:
            engine.dispose()
            application.state.engine = None
            application.state.session_factory = None
            application.state.token_verifier = None

    application = FastAPI(
        title="PipeSentinel API",
        description="Data and ML Pipeline Reliability Platform",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.add_api_route("/health", health_check, methods=["GET"])
    application.add_api_route(
        "/ready", readiness_check, methods=["GET"], response_model=None
    )

    @application.exception_handler(AuthenticationError)
    async def authentication_error_handler(
        _request: Request, error: AuthenticationError
    ) -> JSONResponse:
        message = (
            "Authentication required."
            if error.code == "authentication_required"
            else "Authentication failed."
        )
        return JSONResponse(
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
            content={"detail": {"code": error.code, "message": message}},
        )

    @application.exception_handler(AuthenticationUnavailable)
    async def authentication_unavailable_handler(
        _request: Request, _error: AuthenticationUnavailable
    ) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={
                "detail": {
                    "code": "authentication_unavailable",
                    "message": "Authentication service is temporarily unavailable.",
                }
            },
        )

    application.add_api_route(
        "/api/v1/auth/me",
        authenticated_identity,
        methods=["GET"],
        response_model=None,
    )
    return application


def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "service": "pipesentinel-backend",
    }


def readiness_check(request: Request) -> JSONResponse:
    """Check connectivity only, never claim schema or isolation correctness."""
    engine = cast(Engine | None, getattr(request.app.state, "engine", None))
    if engine is not None:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return JSONResponse({"status": "ready", "service": "pipesentinel-backend"})
        except SQLAlchemyError:
            pass
    return JSONResponse(
        {"status": "not_ready", "service": "pipesentinel-backend"}, status_code=503
    )


def authenticated_identity(
    principal: Annotated[VerifiedPrincipal, Depends(get_current_principal)],
) -> dict[str, str]:
    """Return the verified external identity; this endpoint grants no tenant access."""
    return {"issuer": principal.issuer, "subject": principal.subject}


app = create_app()
