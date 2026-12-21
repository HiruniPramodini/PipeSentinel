"""Database engine management for PipeSentinel."""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from pipesentinel.platform.config import get_settings


def build_engine() -> Engine:
    """Create the configured PostgreSQL engine."""

    settings = get_settings()

    return create_engine(
        settings.database_url.get_secret_value(),
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
        echo=False,
    )
