# Phase 02 database approval and execution record

Status: **Owner-approved scope executed and verified. Awaiting Phase 02 completion review; Phase 03 remains unauthorized.** Earlier authentication-blocked checkpoints are superseded by the canonical-key resolution in the [final report](phase02-review.md).

## Approved scope and actual execution

The owner explicitly approved one new disposable `pipesentinel_test` database inside the existing PipeSentinel PostgreSQL container, scoped schema/grants/defaults, synthetic tests and an empty-table migration roundtrip there, followed by a non-destructive development upgrade only after isolated checks passed.

Executed within that scope:

1. Reproduced the owner's successful canonical migration-key command using project Python from the repository root; both configured logins authenticated after loader reconciliation.
2. Verified expected loopback host port 55432, container PostgreSQL port 5432, database names, roles, restricted flags/memberships and schema ownership. Development contained no user tables and the test database was absent.
3. Ran [setup_test_database.sql](../infra/docker/postgres/setup_test_database.sql) once in `pipesentinel-dev-postgres-1` (`pipesentinel-dev`, postgres:18). Created only `pipesentinel_test` from template0, owned by the existing admin role, and initialized only its app schema/grants/defaults.
4. Verified both test logins, empty table/default-ACL inventory and least-privilege database/schema permissions before test writes.
5. Applied the test migration through the isolated fixture; all 26 PostgreSQL cases passed, including the guarded empty-table roundtrip. The full 109-test suite also passed before development DDL.
6. Regenerated upgrade SQL and confirmed the reviewed artifact matched. A fresh empty development preflight passed; then the initial non-destructive development upgrade executed.
7. Diagnosed a post-upgrade reflection initialization issue read-only, corrected the migration connection's initial search path and passed final Alembic/current metadata checks without further DDL or grant changes.
8. Verified both schemas/privileges and development API readiness. Final full suite: 109 passed, no skips, one existing warning; static/package/lock checks pass.

No database was deleted. Only empty test domain tables underwent downgrade. No development downgrade or user-data deletion, role/password/HBA change, owner .env modification, container lifecycle change, volume removal/recreation, dependency installation, commit or push occurred. Database files naturally changed inside the approved existing storage scope.

## Database and permission scope

Both databases are owned by `pipesentinel_admin`; app and migrated tables are owned by `pipesentinel_migrator`. Runtime has CONNECT and schema USAGE, no database CREATE/TEMP or app CREATE, and no domain/version table privileges. App/migrator have no memberships and no privileged global flags. PUBLIC table access is absent. New test defaults are closed.

Existing development future-table SELECT/INSERT/UPDATE defaults were **not** changed; the initial revision explicitly revokes access on its own new tables. Scoped remediation of those old defaults needs its own owner approval. The bootstrap file has a prepared change, not a live execution record. RLS/authentication/RBAC remain absent; no shared deployment is approved.

## Configuration and private integration variables

Canonical root dotenv migration key: **PIPESENTINEL_MIGRATION_DATABASE_URL**, legacy alias MIGRATION_DATABASE_URL. Canonical runtime key: **PIPESENTINEL_DATABASE_URL**, legacy alias DATABASE_URL. Alembic and the runner share MigrationSettings. Within each source canonical wins; source precedence is explicit arguments, process environment, dotenv, defaults. No credentials or complete connection URLs belong in chat, logs, Git or command arguments.

The [runner](../backend/scripts/run_postgres_tests.py) creates these variables privately in its pytest child's environment:

| Exact variable | Required scope |
|---|---|
| PIPESENTINEL_TEST_MIGRATION_DATABASE_URL | Existing restricted migrator login, loopback endpoint, pipesentinel_test |
| PIPESENTINEL_TEST_DATABASE_URL | Existing restricted runtime login, same endpoint/database |
| PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES | Exactly pipesentinel_test |

The runner derives only the database name in memory; it never edits .env or creates databases/roles. The fixture overrides both migration aliases while using the isolated target and restores process values afterwards. Source/settings tests protect against a stale bare alias silently overriding canonical dotenv in the same source.

## Commands and safeguards

The one-time approved setup command, from repository root, was:

```powershell
Get-Content -LiteralPath infra/docker/postgres/setup_test_database.sql -Raw |
    docker exec -i pipesentinel-dev-postgres-1 psql -X -v ON_ERROR_STOP=1 -U pipesentinel_admin -d postgres
```

Do not rerun it: the test database exists and the script intentionally refuses existing targets. Any partial/unexpected future state requires read-only review, never database deletion or blind retries.

From backend, owner-executable Windows CMD checks against the existing approved test database:

```cmd
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -m integration -v --tb=short -p no:cacheprovider
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -q -p no:cacheprovider --basetemp=.pytest-tmp-phase02-owner --tb=short
.venv\Scripts\python.exe -m alembic current
.venv\Scripts\python.exe -m alembic check
```

The fixture never accepts normal development as a test target. It checks URL roles/host/port/database, rejects query overrides, requires exact consent, verifies actual identities/flags and refuses unexpected tables/rows. Downgrade locks all nine test domain tables, refuses any rows and then drops only empty test tables in its transaction. The database itself is retained.

Both current revision rows are 0001_foundation. The final report records nine domain tables plus version state, 74 domain columns, 13 unique constraints, 10 FKs, 22 CHECKs and 31 total indexes per database. Current read-only schema comparison passes. Existing development data remains empty.

## Review boundary

**DO IT YOURSELF:** review the evidence/diffs and choose the suggested separate commits in [Phase 02 review](phase02-review.md); none was executed. Before Phase 03, explain alias/source precedence, schema reflection timing, composite FKs versus authorization and the closed runtime permission boundary. No new authentication/security implementation or unrelated operational changes are authorized by this execution record.

References reviewed 2026-12-21: [PostgreSQL 18 CREATE DATABASE](https://www.postgresql.org/docs/18/sql-createdatabase.html), [privileges](https://www.postgresql.org/docs/18/ddl-priv.html), [default privileges](https://www.postgresql.org/docs/18/sql-alterdefaultprivileges.html). These describe upstream behavior; executed evidence is in the report.
