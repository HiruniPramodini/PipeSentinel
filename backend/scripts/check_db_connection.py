"""Verify PipeSentinel PostgreSQL connectivity."""

from getpass import getpass

import psycopg


def main() -> int:
    password = getpass("Enter application database password: ")

    try:
        with psycopg.connect(
            host="127.0.0.1",
            port=55432,
            dbname="pipesentinel",
            user="pipesentinel_app",
            password=password,
            connect_timeout=5,
        ) as connection:
            print("Database connection successful.")

            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database(), current_user;")
                identity = cursor.fetchone()
                print("Database and user:", identity)

                cursor.execute("SHOW server_version;")
                print("PostgreSQL version:", cursor.fetchone())

                cursor.execute("SHOW search_path;")
                search_path = cursor.fetchone()
                print("Search path:", search_path)

                cursor.execute(
                    """
                    SELECT
                        has_schema_privilege(
                            current_user, 'app', 'USAGE'
                        ),
                        has_schema_privilege(
                            current_user, 'app', 'CREATE'
                        );
                    """
                )

                permissions = cursor.fetchone()
                print("Schema permissions:", permissions)

                if (
                    identity != ("pipesentinel", "pipesentinel_app")
                    or search_path != ("app",)
                    or permissions != (True, False)
                ):
                    print("Database configuration check failed.")
                    return 1

        print("All database connectivity checks passed.")
        return 0

    except psycopg.Error:
        print("Database check failed; connection details withheld.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
