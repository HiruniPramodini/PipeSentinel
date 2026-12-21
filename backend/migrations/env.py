"""Schema-aware migrations; never consume the runtime DATABASE_URL."""

from collections.abc import MutableMapping
from typing import Any, Literal

from alembic import context
from pydantic import ValidationError
from sqlalchemy import create_engine, pool, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from pipesentinel.platform.config import MigrationSettings
from pipesentinel.platform.database import models  # noqa: F401
from pipesentinel.platform.database.base import Base
from pipesentinel.platform.database.safety import is_test_database


def migration_url() -> str:
    try:
        value = MigrationSettings().migration_database_url
        url = make_url(value.get_secret_value())
        if url.username != "pipesentinel_migrator":
            raise ValueError("Migration role required")
        if (
            url.host not in {"127.0.0.1", "localhost"}
            or not (url.database == "pipesentinel" or is_test_database(url.database))
            or url.query
        ):
            raise ValueError("Unconfirmed migration target")
        return value.get_secret_value()
    except (ValidationError, ValueError):
        raise RuntimeError(
            "Valid local migration database setting with migration role required"
        ) from None


def include_name(
    name: str | None,
    type_: str,
    parent_names: MutableMapping[
        Literal["schema_name", "table_name", "schema_qualified_table_name"], str | None
    ],
) -> bool:
    if type_ == "schema":
        # app may be the connection's default schema, represented as None.
        return name in {None, "app"}
    return True


def configure(**kwargs: Any) -> None:
    context.configure(
        target_metadata=Base.metadata,
        include_schemas=True,
        include_name=include_name,
        version_table_schema="app",
        compare_type=True,
        compare_server_default=True,
        **kwargs,
    )


def run() -> None:
    url = migration_url()
    if context.is_offline_mode():
        configure(url=url, literal_binds=True, dialect_opts={"paramstyle": "named"})
        with context.begin_transaction():
            context.run_migrations()
        return
    engine = create_engine(
        url,
        poolclass=pool.NullPool,
        echo=False,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 3,
            # Set before SQLAlchemy initializes its cached default schema.
            # A later SET search_path leaves that cache stale for reflection.
            "options": "-c search_path=public -c statement_timeout=10000 -c lock_timeout=3000",
        },
    )
    try:
        with engine.connect() as connection:
            identity = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()
            owner = connection.execute(
                text(
                    "SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname='app'"
                )
            ).scalar_one_or_none()
            flags = connection.execute(
                text(
                    "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            ).scalar_one()
            if (
                identity != (make_url(url).database, "pipesentinel_migrator")
                or owner != identity[1]
                or flags
            ):
                raise RuntimeError("Migration identity/schema ownership check failed")
            inventory = connection.execute(
                text(
                    "SELECT schemaname, tablename FROM pg_tables "
                    "WHERE schemaname NOT IN ('pg_catalog', 'information_schema')"
                )
            ).all()
            expected = {("app", table.name) for table in Base.metadata.tables.values()}
            expected.add(("app", "alembic_version"))
            if any(tuple(row) not in expected for row in inventory):
                raise RuntimeError("Unexpected table inventory; owner review required")
            # End inspection transaction so Alembic owns the DDL transaction.
            connection.rollback()
            configure(connection=connection)
            with context.begin_transaction():
                context.run_migrations()
    except SQLAlchemyError:
        raise RuntimeError(
            "Migration database operation failed; details withheld"
        ) from None
    finally:
        engine.dispose()


run()
