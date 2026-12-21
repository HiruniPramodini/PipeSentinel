"""Database session management for PipeSentinel."""

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker


def build_session_factory(
    engine: Engine,
) -> sessionmaker[Session]:
    """Create a session factory using the supplied engine."""

    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
