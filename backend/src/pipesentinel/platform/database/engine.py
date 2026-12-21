"""Database engine management for PipeSentinel."""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from pipesentinel.platform.config import Settings, get_settings


def build_engine(settings: Settings | None = None) -> Engine:
    """Create the configured PostgreSQL engine."""

    settings = settings if settings is not None else get_settings()

    return create_engine(
        settings.database_url.get_secret_value(),
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
        pool_timeout=settings.db_pool_timeout,
        connect_args={
            "connect_timeout": settings.db_connect_timeout,
            "options": f"-c statement_timeout={settings.db_statement_timeout_ms}",
        },
        echo=False,
        hide_parameters=True,
    )
