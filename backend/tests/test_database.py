"""Infrastructure behavior without opening a database connection."""

from typing import Annotated
from unittest.mock import MagicMock, patch

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, configure_mappers

from pipesentinel.api.dependencies import get_session
from pipesentinel.api.main import create_app
from pipesentinel.platform.config import Settings
from pipesentinel.platform.database import models
from pipesentinel.platform.database.base import Base
from pipesentinel.platform.database.engine import build_engine
from pipesentinel.platform.database.session import build_session_factory


def settings() -> Settings:
    return Settings(database_url="postgresql+psycopg://dummy:dummy@127.0.0.1:1/unit")


def test_engine_is_lazy_and_configured() -> None:
    configured = settings()
    with patch("pipesentinel.platform.database.engine.create_engine") as create:
        build_engine(configured)
    options = create.call_args.kwargs
    assert options["pool_pre_ping"] is True
    assert options["echo"] is False
    assert options["hide_parameters"] is True
    assert options["pool_timeout"] == 5
    assert options["pool_size"] == 3
    assert options["max_overflow"] == 2
    assert options["connect_args"] == {
        "connect_timeout": 3,
        "options": "-c statement_timeout=3000",
    }


def test_factory_does_not_open_connections() -> None:
    engine = build_engine(settings())
    try:
        factory = build_session_factory(engine)
        with factory() as first, factory() as second:
            assert first is not second
            assert first.bind is engine
            assert first.autoflush is False
            assert first.expire_on_commit is False
    finally:
        engine.dispose()


def test_lifespan_and_readiness_success() -> None:
    engine = MagicMock()
    with patch("pipesentinel.api.main.build_engine", return_value=engine) as build:
        app = create_app(settings())
        build.assert_not_called()
        with TestClient(app) as client:
            assert client.get("/health").json() == {
                "status": "healthy",
                "service": "pipesentinel-backend",
            }
            for _ in range(2):
                assert client.get("/ready").json()["status"] == "ready"
            assert app.state.engine is engine
            build.assert_called_once()
            engine.dispose.assert_not_called()
        engine.dispose.assert_called_once()
        assert app.state.engine is None
        statement = (
            engine.connect.return_value.__enter__.return_value.execute.call_args.args[0]
        )
        assert str(statement) == "SELECT 1"


def test_readiness_failure_is_generic() -> None:
    engine = MagicMock()
    engine.connect.side_effect = OperationalError(
        "secret-url", {}, Exception("password")
    )
    with (
        patch("pipesentinel.api.main.build_engine", return_value=engine),
        TestClient(create_app(settings())) as client,
    ):
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {
            "status": "not_ready",
            "service": "pipesentinel-backend",
        }
        assert "password" not in response.text
        assert client.get("/health").status_code == 200


def test_readiness_without_lifespan_fails_closed() -> None:
    with TestClient(create_app(settings())) as client:
        client.app.state.engine = None
        assert client.get("/ready").status_code == 503


def test_shutdown_disposes_after_request_exception() -> None:
    engine = MagicMock()
    app = create_app(settings())

    @app.get("/explode")
    def explode() -> None:
        raise ValueError("test error")

    with (
        patch("pipesentinel.api.main.build_engine", return_value=engine),
        pytest.raises(ValueError, match="test error"),
        TestClient(app) as client,
    ):
        client.get("/explode")
    engine.dispose.assert_called_once()


@pytest.mark.parametrize("failed", [False, True])
def test_request_dependency_cleanup_never_commits(failed: bool) -> None:
    engine = build_engine(settings())
    factory = build_session_factory(engine)
    session = factory()
    app = create_app(settings())
    request = MagicMock()
    request.app = app
    app.state.session_factory = lambda: session
    with (
        patch.object(session, "close", wraps=session.close) as close,
        patch.object(session, "commit") as commit,
    ):
        dependency = get_session(request)
        assert next(dependency) is session
        if failed:
            with pytest.raises(ValueError):
                dependency.throw(ValueError("failed service"))
        else:
            with pytest.raises(StopIteration):
                next(dependency)
        close.assert_called_once()
        commit.assert_not_called()
    engine.dispose()


def test_dependency_is_usable_in_fastapi() -> None:
    app = create_app(settings())
    received = []

    @app.get("/session-test")
    def route(session: Annotated[Session, Depends(get_session)]) -> dict[str, bool]:
        received.append(session)
        return {"transaction": session.in_transaction()}

    with TestClient(app) as client:
        assert client.get("/session-test").json() == {"transaction": False}
        assert client.get("/session-test").status_code == 200
    assert received[0] is not received[1]


def test_model_registration_and_safe_representation() -> None:
    configure_mappers()
    # Model metadata includes the pending additive organization-receipt proposal.
    assert len(Base.metadata.tables) == 10
    assert all(table.schema == "app" for table in Base.metadata.tables.values())
    for table in Base.metadata.tables.values():
        assert all(constraint.name for constraint in table.constraints)
        assert all(fk.ondelete == "RESTRICT" for fk in table.foreign_key_constraints)
        assert table.c.id.server_default is not None
        assert table.c.created_at.type.timezone
    credential = models.ProducerCredential(secret_verifier=b"not-a-real-verifier")
    assert "not-a-real-verifier" not in repr(credential)
    assert models.ProducerCredential.__mapper__.attrs.secret_verifier.deferred


def test_uncommitted_session_context_is_closed_without_database() -> None:
    engine = build_engine(settings())
    session = build_session_factory(engine)()
    with session:
        session.begin()
        assert session.in_transaction()
    assert not session.in_transaction()
    engine.dispose()


def test_native_runner_uses_validated_settings() -> None:
    from pipesentinel.__main__ import main

    with (
        patch("pipesentinel.__main__.get_settings", return_value=settings()),
        patch("pipesentinel.__main__.uvicorn.run") as run,
    ):
        main()
    run.assert_called_once_with(
        "pipesentinel.api.main:app", host="127.0.0.1", port=8100, log_level="info"
    )
