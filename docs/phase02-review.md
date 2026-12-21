# Phase 02 implementation and verification report

Status: **All scoped Phase 02 implementation/verification gates passed; awaiting owner completion review. Phase 03 has not begun.** Mode: **CODEX ASSISTED**, explicitly authorized. No production-readiness, product-release or tenant-isolation claim. This final checkpoint supersedes the earlier blocked-at-authentication reports.

## Outcome and actual results

| Check | Actual result |
|---|---|
| Owner's exact canonical saved-URL command, repository root/project interpreter | Authenticated as `pipesentinel_migrator` in `pipesentinel`; reproduced successfully |
| Shared configured migration/runtime loaders | Both authenticated against approved loopback host port 55432; expected roles/database/schema confirmed |
| Approved setup SQL | Created only `pipesentinel_test`, its `app` schema and scoped grants/defaults in the existing PipeSentinel PostgreSQL container |
| Initial isolated run | **26 PostgreSQL tests passed**, 83 deselected, one existing warning; 1.64 seconds |
| Complete isolated suite before development upgrade | **109 passed**, no skips, one warning; 1.88 seconds |
| Final complete suite after fixes | **109 passed**, no skips, one warning; 2.37 seconds |
| Isolated roundtrip | Passed: guarded empty-table downgrade/upgrade only in `pipesentinel_test`; database retained |
| Development upgrade | Reviewed non-destructive `0001_foundation` applied only after isolated gates passed and fresh empty-development preflight |
| Final `alembic current` / `check` | `0001_foundation (head)` / `No new upgrade operations detected.` |
| Actual schema inspection, both databases | Nine ORM tables plus version table; all expected columns, nullability, types/defaults, PK/unique/CHECK/FK/index definitions and owners verified; zero domain rows |
| Runtime/PUBLIC table privileges | No runtime domain/version SELECT/INSERT/UPDATE/DELETE/TRUNCATE/REFERENCES/TRIGGER; no PUBLIC table grants |
| API smoke check against real runtime database | `/health` 200; `/ready` 200; zero connections checked out afterwards; resources cleared on shutdown |
| Ruff lint | Passed: `src tests migrations scripts` |
| Ruff format check | Passed: 32 Python files already formatted |
| Mypy | Passed: 23 source/migration/script files |
| `uv pip check` | 38 installed packages checked, all compatible |
| `uv lock --check --offline` | Succeeded, 39 resolved packages; no dependency or lock changes |
| `git diff --check` | Passed; 106 local documentation links checked, none broken |

Final warning: Starlette TestClient deprecates its HTTPX integration. No new dependency was installed and the warning was not suppressed. It requires a separately reviewed dependency update, not a fabricated clean-warning result.

## Execution environment discrepancy and correction

The owner used **`PIPESENTINEL_MIGRATION_DATABASE_URL`** from the real root `.env`; earlier tooling used **`MIGRATION_DATABASE_URL`**. The latter legacy setting failed, while the canonical setting succeeded with the exact command the owner supplied. Codex should have compared both names sooner; its repeated legacy-key failures did not establish that the repaired canonical password was wrong.

Verified environment: `backend/.venv/Scripts/python.exe`, Python **3.13.18**, repository root `C:/Users/hirun/Desktop/PipeSentinel`, and the expected absolute root `.env` resolution. Both successful loaders use synchronous PostgreSQL/Psycopg and the intended host/port/database/role. Earlier read-only diagnostics also confirmed the host/runtime and container paths reached the same PostgreSQL process. There was no demonstrated Python-version, CWD, sandbox or server discrepancy causing the canonical-key success. Migration settings are uncached; cached runtime settings are cleared in unit tests and fresh processes were used for diagnostics.

`MigrationSettings` is now shared by Alembic and the test runner. Within a single source, the canonical prefixed key wins over a stale bare alias. Runtime database settings follow the same convention. Across sources, explicit initialization wins over process environment, then dotenv, then defaults; even a legacy environment variable can intentionally override a canonical dotenv value. Regression tests cover these cases and secret redaction. Unit tests prevent the owner's actual settings from entering their test configurations.

The `.env.example` uses prefixed placeholders. The actual repaired `.env` was never edited or printed. Passwords/full URLs were not logged or placed in command arguments. The three integration variables are supplied privately in the pytest child environment by the runner; no test credentials are persisted in Git or dotenv.

## Database execution and safety evidence

The approved [setup script](../infra/docker/postgres/setup_test_database.sql) ran in `pipesentinel-dev-postgres-1`, verified Compose project `pipesentinel-dev`, image `postgres:18`, `127.0.0.1:55432 -> 5432/tcp`. It refused an existing test database, checked restricted existing roles/memberships, created `pipesentinel_test` from `template0`, and configured only that new database. No global role attributes, passwords or memberships changed.

Both password logins and effective database/schema grants were verified before isolated writes. The new database had no user tables or default table ACLs. Runtime received CONNECT and app USAGE, no database CREATE/TEMP or schema CREATE; migrator owns app. Integration URLs must match the same explicitly disposable local database and separate expected roles. Query overrides and ordinary development targets are rejected before connection; actual identities/flags are verified before DDL.

The isolated fixture upgrades through Alembic, uses rollback/savepoints for most synthetic records and deletes only the commit test's own UUID-addressed row. Downgrade requires matching test consent, locks all nine tables, and refuses any rows before dropping **empty test tables**. Roundtrips never targeted development and never deleted the database. Test defaults grant no runtime domain access.

After all isolated cases and the complete suite passed, the current offline upgrade SQL was regenerated and matched the reviewed artifact. A fresh preflight found empty expected development tables, restricted migrator flags and correct app ownership. Only then did `alembic upgrade head` run against `pipesentinel`. No pre-existing development user data existed or was deleted.

Post-upgrade comparison initially failed due to reflection initialization, not missing tables. Development's role defaults search_path to app; SQLAlchemy cached app as the default schema before a later SET changed the server path to public. The actual ten-table inventory and head revision were present. Mutations paused while this was diagnosed read-only. Alembic now supplies `search_path=public` in connection startup options **before** dialect initialization. This changes only its NullPool connection, not role/global configuration. Subsequent Alembic check and independent schema comparison passed on both databases. The PostgreSQL metadata case now also executes Alembic's own check. Upgrade SQL remained unchanged; no compensating DDL, downgrade or permission relaxation was used.

## Actual schema inventory

Both databases have the same verified domain metadata:

| Table | Columns | PKs | Unique constraints | FKs | CHECKs | Non-unique indexes |
|---|---:|---:|---:|---:|---:|---:|
| organizations | 7 | 1 | 1 | 0 | 3 | 0 |
| users | 6 | 1 | 0 | 0 | 2 | 0 |
| organization_memberships | 7 | 1 | 2 | 2 | 2 | 2 |
| user_identities | 5 | 1 | 1 | 1 | 1 | 1 |
| workspaces | 8 | 1 | 2 | 1 | 2 | 0 |
| pipelines | 11 | 1 | 3 | 1 | 3 | 1 |
| producer_credentials | 13 | 1 | 2 | 1 | 5 | 1 |
| workspace_memberships | 8 | 1 | 1 | 2 | 2 | 2 |
| producer_credential_scopes | 9 | 1 | 1 | 2 | 2 | 1 |
| **Domain totals** | **74** | **9** | **13** | **10** | **22** | **8** |

Six FKs are composite ownership references; every FK has ON DELETE RESTRICT. Domain constraints total 54, with 30 indexes including PK/unique indexes. Alembic's separate version table adds one PK/index: **10 physical tables and 31 indexes** in app. Both revision rows read `0001_foundation`. All nine domain tables contain zero rows after verification.

Inspection compared table/column/nullability inventory, PostgreSQL types/server defaults through Alembic metadata comparison, PK and scoped unique column tuples, full FK tuples/actions, CHECK names/counts and rendered definitions, and non-unique index columns. Integration tests exercise representative rejection/transaction cases; this is not exhaustive verification of every possible input or concurrency interleaving.

## Privilege evidence and limitations

Both databases are owned by `pipesentinel_admin`; app and all ten tables are owned by `pipesentinel_migrator`. Both app/migrator logins have zero memberships and false superuser/CREATEDB/CREATEROLE/replication/BYPASSRLS flags. The runtime role has app USAGE but no schema CREATE. Its domain and migration-version table privileges are closed; SELECT 1 succeeds. PUBLIC has no table privileges. Privilege-denial tests passed without weakening permissions.

**Remaining gated issue:** development's pre-existing migrator default grants still include runtime SELECT/INSERT/UPDATE for future app tables. The applied revision explicitly revokes access on its new tables, so current table access is closed. New test-database defaults are empty. The prepared bootstrap file removes broad future defaults, but was not reapplied to development: that existing-default change requires its own exact-scope owner approval. Review/revoke grants in every subsequent migration until remediation is approved.

RLS is enabled on **zero** tables. No human authentication, RBAC, workspace action enforcement, producer verification algorithm or trusted tenant transaction context exists. Composite ownership consistency is not read isolation. Last-active-owner continuity, immutable ownership through services, identity linking, revocation semantics, narrow privileged lookups, audit design and maintenance/deletion workflows remain Phase 03/design work. No shared/public deployment is authorized.

No backup/restore, vulnerability scan, load/performance, production packaging/deployment or optional ML/AI compatibility claim. The prior template-password exposure assessment/rotation remains owner responsibility if that value was ever used. Resource defaults/index costs are unbenchmarked. The source package is not installed editable: direct `python -m pipesentinel` needs PYTHONPATH; Uvicorn supports the existing source layout with `--app-dir src`. API verification used in-process TestClient and the real database, not an externally listening server.

## Current source tree and file purposes

Ignored credentials, environments and caches are omitted:

```text
.env.example, .gitignore, AGENTS.md, README.md
backend/
  pyproject.toml, uv.lock, alembic.ini
  migrations/env.py, script.py.mako, 0001_foundation.sql
  migrations/versions/0001_foundation.py
  scripts/check_db_connection.py, run_postgres_tests.py
  src/pipesentinel/
    __init__.py, __main__.py
    api/__init__.py, main.py, dependencies.py
    identity/__init__.py, models.py
    registry/__init__.py, models.py
    integrations/__init__.py, models.py
    platform/__init__.py, config.py
    platform/database/__init__.py, engine.py, session.py, base.py, models.py, safety.py
  tests/conftest.py, test_health.py, test_config.py, test_config_foundation.py
  tests/test_database.py, test_database_safety.py, test_database_aliases.py
  tests/test_migrations.py, integration/test_postgres.py
infra/docker/compose.yaml
infra/docker/postgres/bootstrap.sql, setup_test_database.sql
docs/                          architecture, security, API, testing, operations,
                               design, status, roadmap, review and ADRs 0001-0008
```

| File/group | Purpose/change |
|---|---|
| `.env.example` | Placeholder-only canonical configuration, including database aliases/timeouts; actual .env untouched |
| `backend/pyproject.toml` | Integration marker and explicit Ruff first-party package; no dependency changes; uv.lock unchanged |
| `platform/config.py` | Shared typed runtime/migration settings, canonical and compatibility aliases, precedence, masking and validation |
| `platform/database/engine.py` | Explicit/lazy pooled engine with bounded waits, pre-ping, disabled echo and hidden SQL parameters |
| `platform/database/session.py` | Completed owner's untracked stub with typed explicit-engine factory, autoflush=False, expire_on_commit=False |
| `platform/database/base.py` | Single app metadata/naming registry, UUID and timestamp mixins |
| `platform/database/models.py` | Explicit tooling/migration model registration; no cross-module write bypass |
| `platform/database/safety.py` | Disposable-target/role/consent validation before test connections; no tenant authorization claim |
| `identity/__init__.py`, `identity/models.py` | Identity module boundary and six organization/user/workspace models |
| `registry/__init__.py`, `registry/models.py` | Registry boundary and pipeline persistence |
| `integrations/__init__.py`, `integrations/models.py` | Integration boundary, credential metadata/scopes; deferred raise-on-access verifier and safe default repr |
| `api/main.py` | App factory, lifespan resources/disposal, preserved health and generic readiness |
| `api/dependencies.py` | One Session per request, guaranteed close, no implicit commit |
| `__main__.py` | Optional native Uvicorn runner using validated host/port; source import path must be supplied |
| `backend/alembic.ini` | Source-layout paths and schema-aware migration entrypoint, no credential literals |
| `migrations/env.py` | Shared migrator settings, target/identity/inventory guards, early search path, NullPool, safe errors |
| `migrations/script.py.mako` | Future typed revision template |
| `migrations/versions/0001_foundation.py` | Frozen dependency-ordered schema/index/constraint operations and scoped revokes; guarded empty-test downgrade |
| `migrations/0001_foundation.sql` | Reviewed, credential-free offline upgrade artifact |
| `scripts/run_postgres_tests.py` | Shared loaders, private in-memory test URLs, exact test consent and pytest child environment |
| `scripts/check_db_connection.py` | Existing independent manual connectivity diagnostic; now withholds raw connection errors |
| `tests/conftest.py` | Unit environment/dotenv isolation and cached-settings cleanup; leaves explicit integration scope available |
| `tests/test_config_foundation.py`, `test_database_aliases.py` | Settings requirements/bounds/redaction plus canonical/stale alias and source-precedence regressions |
| `tests/test_database.py` | Engine/factory/lifespan/readiness/dependency/registration/native-runner unit checks |
| `tests/test_database_safety.py` | Unsafe target/query/role/consent rejection, row-preserving downgrade guards and private runner behavior |
| `tests/test_migrations.py` | Offline SQL/revision snapshot and migration target rejection |
| `tests/integration/test_postgres.py` | 26 actual PostgreSQL cases covering schema/Alembic, transactions, constraints, scopes, verifier access, privileges and roundtrip |
| Existing health/config tests and platform __init__ | Preserved behavior plus minor required formatting/newline adjustments |
| `infra/docker/postgres/setup_test_database.sql` | Approved new-database-only setup; executed once, refuses rerun on existing target |
| `infra/docker/postgres/bootstrap.sql` | Prepared fail-closed future grants, not reapplied to development; compose.yaml unchanged |
| AGENTS/README and relevant docs/ADRs | Current authorization/boundary, architectural decisions, actual evidence, limitations and handoff |

Source paths in the table are relative to `backend/src/pipesentinel` unless otherwise prefixed; migrations/scripts/tests are under backend.

## Actual commands and owner-executable Windows CMD workflow

Actual checks used the project interpreter. From `backend`, rerun the approved isolated suite privately:

```cmd
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -m integration -v --tb=short -p no:cacheprovider
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -q -p no:cacheprovider --basetemp=.pytest-tmp-phase02-owner --tb=short
.venv\Scripts\python.exe -m alembic current
.venv\Scripts\python.exe -m alembic check
.venv\Scripts\python.exe -m ruff check src tests migrations scripts
.venv\Scripts\python.exe -m ruff format --check src tests migrations scripts
.venv\Scripts\python.exe -m mypy src migrations scripts
uv pip check
uv lock --check --offline
git diff --check
```

Do not rerun setup: `pipesentinel_test` already exists. Do not downgrade development. Full-suite tests modify only the explicit disposable target and refuse nonempty domain tables. No need to reinstall tools or alter global Python. uv 0.13.13 was used for the final offline compatibility/lock checks; installed executables inaccessible in the sandbox were executed through approved escalation.

A future authorized loopback launch from backend can use `uv run --offline --no-sync uvicorn pipesentinel.api.main:app --app-dir src --host 127.0.0.1 --port 8100`. It is not an executed server check here. The native module runner instead needs an importable src package/PYTHONPATH; no editable installation was performed.

## Phase 02 acceptance review

| Gate | Result |
|---|---|
| Accepted architecture/stack preserved | Pass: monorepo, modular monolith, batch-first, Python 3.13, synchronous database access |
| Configuration consistency and secret handling | Pass: canonical/legacy aliases tested; owner .env preserved; no credential disclosure/reset |
| Engine/session/lifespan/dependency/readiness | Pass: unit checks plus real runtime readiness and cleanup |
| Typed nine-model/schema foundation | Pass: explicit app schema, named constraints/defaults/indexes and restrictive ownership links |
| Safe isolated setup and migration | Pass: approved resource scope and roles; no global privilege changes |
| PostgreSQL transaction/constraint/privilege verification | Pass: all 26 integration cases; schema inspection; runtime remains closed |
| Disposable roundtrip | Pass: empty-test only; no database deletion or development downgrade |
| Conditional development upgrade | Pass: applied after isolated gates; final revision/schema/readiness verified |
| Complete suite and static/dependency/lock checks | Pass: 109 tests, no skips; checks above |
| Documentation/learning/evidence review | Prepared for owner review; link/diff checks recorded at final review |
| Phase 02 engineering verification | Complete within documented local scope; owner acceptance pending |
| Phase 03 and shared deployment | Not authorized/not implemented; separate security and operational gates remain |

## LEARN FIRST and INTERVIEW READY

| Concept | Explain in your own words |
|---|---|
| Engine versus Session | Engine is the reusable per-process connection/pool infrastructure; Session tracks one request/work unit. Sessions are mutable and not shared across concurrent requests. |
| Pooling and lifespan | Pooling reuses bounded connections; pre-ping checks stale connections but cannot rescue a failed transaction. Lifespan creates/disposes resources; imports/startup do not create tables or migrate. |
| Transactions/ACID | Services begin before their first query, commit a successful unit and roll back exceptions. Dependency close never silently commits. Autoflush=False does not disable commit flushing; reads can autobegin. Isolation/storage guarantees still matter. |
| Declarative ORM | One typed registry maps domain records to schema-qualified PostgreSQL tables. UUID/time defaults are server-side. ORM updates maintain updated_at; raw SQL must maintain it explicitly; now() is a transaction timestamp. |
| Composite FKs | A valid workspace/pipeline ID must also match its organization tuple. This prevents invalid relationships but does not authorize reads or enforce tenant isolation. Relationships are view-only navigation; services own writes. |
| Alembic and search path | Frozen reviewed revisions differ from create_all. Default schema is cached at initial connection: set it early for consistent reflection. Applied migration state and actual schema must both be verified. |
| Privileges versus authorization | CONNECT, schema USAGE/CREATE, table privileges and row/action authorization are distinct. Current runtime table access stays closed; future grants/RLS require explicit review. |
| Configuration aliases | A working canonical key can coexist with a stale legacy key. Compare exact keys and source precedence before blaming a password, shell or interpreter. Secrets stay masked/private. |
| Unit versus integration | Mocks test failure paths; real PostgreSQL proves selected constraint/transaction/migration behavior. Earlier skipped cases were unknown, not success. Final suite executed all of them. |

**DO IT YOURSELF:** review the changes, reproduce the safe checks if desired, and explain why development cannot be a disposable target, why owner continuity needs concurrency control, why viewer/operator roles in rows do not enforce RBAC, and why runtime DML is still denied. Owner review/commit choices remain independent; no Phase 03 implementation starts now.

References reviewed 2026-12-21, describing upstream behavior rather than proving integration: [SQLAlchemy 2.1 sessions](https://docs.sqlalchemy.org/en/21/orm/session_api.html), [Alembic runtime configuration](https://alembic.sqlalchemy.org/en/latest/api/runtime.html), [Alembic schema/search-path cookbook](https://alembic.sqlalchemy.org/en/latest/cookbook.html), [PostgreSQL 18 privileges](https://www.postgresql.org/docs/18/ddl-priv.html).

## Separate meaningful commits — suggestions only

From repository root, inspect each staged diff, preserve unrelated owner changes and never stage .env or ignored test artifacts. These commands were **not executed**:

```cmd
git add -- .env.example backend/pyproject.toml backend/src/pipesentinel/platform/config.py backend/tests/conftest.py backend/tests/test_config.py backend/tests/test_config_foundation.py backend/tests/test_database_aliases.py
git diff --cached --check
git commit -m "fix(config): reconcile canonical database URL aliases"

git add -- backend/alembic.ini backend/migrations backend/src/pipesentinel/__main__.py backend/src/pipesentinel/api backend/src/pipesentinel/platform/__init__.py backend/src/pipesentinel/platform/database backend/src/pipesentinel/identity backend/src/pipesentinel/registry backend/src/pipesentinel/integrations backend/scripts backend/tests/test_health.py backend/tests/test_database.py backend/tests/test_database_safety.py backend/tests/test_migrations.py backend/tests/integration
git diff --cached --check
git commit -m "feat(database): add verified persistence and lifecycle foundation"

git add -- infra/docker/postgres/setup_test_database.sql infra/docker/postgres/bootstrap.sql
git diff --cached --check
git commit -m "chore(postgres): add scoped disposable database setup"

git add -- AGENTS.md README.md docs
git diff --cached --check
git commit -m "docs(phase02): record verified foundation and completion boundary"
```

## Proposed next sequence — requires owner approval

Review/accept Phase 02 first. Phase 03 should resolve OIDC/session/bootstrap and identity linking; trusted context and narrow lookup; organization/workspace action rules and last-owner concurrency; producer verifier/revocation design; transaction-local RLS and per-table grants; audit and negative authorization tests across pools/transactions. Exact scope and independent owner tasks must be approved before implementation. No public/shared deployment before cumulative security, abuse, recovery and operational gates pass.
