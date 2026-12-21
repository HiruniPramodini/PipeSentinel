"""Fail-closed local disposable-target checks; not tenant authorization."""

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


def is_test_database(name: str | None) -> bool:
    return name == "pipesentinel_test" or bool(
        name and name.startswith("pipesentinel_test_")
    )


def validate_test_targets(
    migration: str, runtime: str, consent: str | None
) -> tuple[URL, URL]:
    """Validate both endpoints before opening either connection.

    Reject query parameters: Psycopg options such as dbname/host/user could
    otherwise override the components that were checked here.
    Never include raw URLs or exception details in validation failures.
    """
    try:
        migrator, application = make_url(migration), make_url(runtime)
        for url in (migrator, application):
            if (
                url.drivername != "postgresql+psycopg"
                or url.host not in {"127.0.0.1", "localhost"}
                or not is_test_database(url.database)
                or url.query
                or consent != url.database
            ):
                raise ValueError
        if (
            (migrator.host, migrator.port or 5432, migrator.database)
            != (application.host, application.port or 5432, application.database)
            or migrator.username != "pipesentinel_migrator"
            or application.username != "pipesentinel_app"
        ):
            raise ValueError
        return migrator, application
    except (ArgumentError, ValueError, TypeError):
        raise ValueError(
            "Explicit matching local disposable test targets, restricted roles, "
            "no URL query overrides and exact schema-change consent required"
        ) from None
