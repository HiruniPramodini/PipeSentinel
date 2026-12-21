"""Request-scoped infrastructure; services own explicit transactions."""

from collections.abc import Iterator
from typing import cast

from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker


def get_session(request: Request) -> Iterator[Session]:
    """Close on every exit; closing rolls back any uncommitted transaction.

    Services use ``with session.begin():`` before their first query/write.
    Successful requests are never implicitly committed by this dependency.
    Phase 03 must establish trusted tenant context inside every transaction.
    """
    factory = cast(sessionmaker[Session], request.app.state.session_factory)
    with factory() as session:
        yield session
