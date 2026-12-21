"""Run approved disposable PostgreSQL tests without putting secrets in commands.

Reads existing connection credentials, replaces only the database name in memory,
and supplies the three explicit test variables to one pytest subprocess.
This script creates no database/role and never edits the owner's .env.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--allow-schema-changes", required=True)
    arguments, pytest_arguments = parser.parse_known_args()
    backend = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(backend / "src"))
    from pipesentinel.platform.config import MigrationSettings, Settings
    from pipesentinel.platform.database.safety import validate_test_targets

    environment = os.environ.copy()
    try:
        migration = MigrationSettings().migration_database_url.get_secret_value()
        runtime = Settings().database_url.get_secret_value()
        migration_url = make_url(migration).set(database=arguments.database)
        runtime_url = make_url(runtime).set(database=arguments.database)
        targets = validate_test_targets(
            migration_url.render_as_string(hide_password=False),
            runtime_url.render_as_string(hide_password=False),
            arguments.allow_schema_changes,
        )
    except (ArgumentError, ValidationError, ValueError, TypeError):
        print(
            "Test target rejected; check local credentials, target and explicit consent."
        )
        return 2
    environment.update(
        PIPESENTINEL_TEST_MIGRATION_DATABASE_URL=targets[0].render_as_string(
            hide_password=False
        ),
        PIPESENTINEL_TEST_DATABASE_URL=targets[1].render_as_string(hide_password=False),
        PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES=arguments.allow_schema_changes,
    )
    print(
        f"Approved test scope: {arguments.database}; migration/runtime logins separate.",
        flush=True,
    )
    if pytest_arguments[:1] == ["--"]:
        pytest_arguments = pytest_arguments[1:]
    # No shell interpolation; credentials travel only in the child environment.
    return subprocess.run(
        [sys.executable, "-m", "pytest", *pytest_arguments],
        cwd=backend,
        env=environment,
        check=False,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
