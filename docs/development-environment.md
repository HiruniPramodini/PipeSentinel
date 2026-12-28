# Development environment and owner-led verification plan

**Formal scoped acceptance, 2026-12-27:** the owner accepted [Phase 03.03](phase03-03-acceptance-review.md) based on preserved-cluster/volume recovery from 55432 to 15432, the reviewed test-only receipt/function migration and grants, 78 PostgreSQL passes and 353 full-suite passes with zero skips and passing static checks. This does not accept all Phase 03, production authentication/authorization or tenant isolation. Residual security and lifecycle gates remain; the [03.04 owner-led matrix exercise](phase03-04-organization-action-policy-plan.md) must be approved before implementation. Historical evidence below retains its original scope/counts.

**2026-12-27 endpoint preparation:** [Controlled host-port migration](postgres-host-port-migration.md) prepares `127.0.0.1:15432 -> 5432` on the existing volume. Recreation and private environment edits remain unexecuted. Historical 55432 observations below remain unchanged.

Assessment date: 2026-12-09, user timezone Asia/Colombo. Phase 01A and Phase 01B.1 are documentation work; Phase 01B assessment was read-only. No packages/runtimes were installed or Docker resources modified by these phases. That historical authorization excluded setup, manifests/locks, services, global settings and permission bypass. Current explicit Phase 02 authorization and results are recorded in the latest checkpoint below.
## Document Status

This document preserves the original Phase 01A and Phase 01B development environment assessment as historical engineering evidence.

The initial observations, restrictions, proposed decisions, and unverified assumptions describe the project at the time of that assessment. They must not be interpreted as the current implementation status.

Previously recorded checkpoint narrative reports that subsequent owner-authorized implementation established the Python runtime, dependency management workflow, PostgreSQL infrastructure, database access controls, application configuration, and automated testing foundation.

Refer to [development status](development-status.md) for the Phase 02.11 evidence boundary. Results below are previously recorded checkpoint claims, not independently rerun verification in this review.

## Current Development Environment and Implementation Status

The following information supersedes outdated implementation-status statements in the initial environment assessment while preserving the original observations as historical evidence.

### Previously recorded development environment (not rerun)

| Component | Version / Configuration | Status |
|---|---|---|
| Operating system | Windows | Operational |
| System Python | 3.13.0 | Preserved |
| Project Python | 3.13.18 | Installed and verified |
| uv | 0.13.13 | Operational |
| Git | 2.50.1.windows.1 | Operational |
| Node.js | 24.15.0 | Available |
| npm | 11.12.1 | Available |
| Docker | 29.7.2 | Operational |
| Docker Compose | 5.3.1 | Operational |
| PostgreSQL | 18.7 | Operational |
| Python virtual environment | backend/.venv | Verified |
| Dependency manifest | backend/pyproject.toml | Implemented |
| Dependency lockfile | backend/uv.lock | Verified |

### Backend Technology Versions

| Technology | Installed Version |
|---|---|
| FastAPI | 0.168.0 |
| Uvicorn | 0.56.0 |
| Pydantic | 2.14.4 |
| Pydantic Settings | 2.16.4 |
| SQLAlchemy | 2.1.10 |
| Psycopg | 3.3.10 |
| Alembic | 1.20.1 |
| Pytest | 9.2.0 |
| HTTPX | 0.29.0 |
| Starlette | 1.10.0 |
| Ruff | 0.17.7 |
| Mypy | 2.4.1 |

The installed dependency set passed the uv package compatibility check. The dependency lockfile also passed offline verification.

These checks establish dependency consistency for the current environment, not compatibility with every future PipeSentinel dependency.

### PostgreSQL Infrastructure

PostgreSQL is deployed locally through Docker Compose using project-scoped infrastructure.

| Configuration | Value |
|---|---|
| Compose project | pipesentinel-dev |
| Database image | postgres:18 |
| Database name | pipesentinel |
| Host binding | 127.0.0.1 |
| Host port | 15432 verified after approved recreation; previous 55432 is excluded by Windows |
| Container port | 5432 |
| Application schema | app |
| Persistent volume | pipesentinel-dev_postgres_data |
| PostgreSQL memory limit | 768 MiB |
| PostgreSQL CPU limit | 1.0 |

Implemented infrastructure files:

- infra/docker/compose.yaml
- infra/docker/postgres/bootstrap.sql

The PostgreSQL container health check and direct database connectivity have been verified. Persistent storage is configured through a named Docker volume.

Resource limits are initial development settings and have not been validated through production workload benchmarks.

### Database Access Control

PipeSentinel separates administrative, migration, and application database responsibilities.

| Database Role | Responsibility |
|---|---|
| pipesentinel_admin | Database administration and infrastructure bootstrap |
| pipesentinel_migrator | Application schema ownership and database migrations |
| pipesentinel_app | Restricted application database access |

The application role has schema usage and default SELECT, INSERT, and UPDATE permissions on tables created by the migration role in the application schema.

Manual permission tests verified that the application role could perform authorized data operations while unauthorized DELETE, CREATE, ALTER, and DROP operations on the test objects were rejected.

The PostgreSQL bootstrap script supports repeatable local database role and schema initialization.

Database role separation does not establish tenant isolation. Tenant ownership constraints, authorization enforcement, and cross-tenant access tests remain separate implementation requirements.

### Python Database Connectivity

A PostgreSQL connectivity diagnostic script is available at:

backend/scripts/check_db_connection.py

The diagnostic verifies:

- PostgreSQL connectivity through Psycopg.
- Expected database identity.
- Expected application database role.
- PostgreSQL server version.
- Application schema search path.
- Schema usage permissions.
- Absence of application schema creation privileges.

The diagnostic passed against the local PostgreSQL instance.

SQLAlchemy engine integration, connection pooling behaviour, and transaction management require separate implementation and verification.

## Backend Application Configuration

PipeSentinel uses Pydantic Settings to provide centralized, typed, validated, and reusable application configuration.

Implementation:

backend/src/pipesentinel/platform/config.py

### Configuration Variables

| Variable | Default | Description |
|---|---|---|
| PIPESENTINEL_ENV | development | Application environment |
| LOG_LEVEL | INFO | Application logging level |
| HOST | 127.0.0.1 | API server bind address |
| PORT | 8100 | API server port |
| DATABASE_URL | Required | PostgreSQL connection URL |
| DB_POOL_SIZE | 3 | Regular connection pool capacity |
| DB_MAX_OVERFLOW | 2 | Maximum additional connections |

### Configuration Loading

Configuration is loaded in the following precedence order:

1. Explicit initialization arguments.
2. Operating system environment variables.
3. Project root dotenv file.
4. Field defaults.

Application settings are cached using functools.lru_cache to avoid repeated configuration initialization.

### Configuration Validation

The application configuration module validates:

- Supported application environments.
- Supported logging levels.
- Server port boundaries.
- Required database connection URLs.
- PostgreSQL and Psycopg driver selection.
- Database hostname, username, and database name.
- Database port boundaries.
- Minimum database connection pool size.
- Non-negative maximum overflow values.

The configured pool size of three and maximum overflow of two are initial development defaults. They represent a proposed maximum of five simultaneous checked-out connections per SQLAlchemy engine when the engine is implemented with these settings.

Connection pooling performance has not yet been measured.

### Configuration Security

Database connection URLs are represented using Pydantic SecretStr to reduce accidental credential exposure.

SecretStr provides masking rather than encryption.

Actual credentials must remain in the ignored project root dotenv file or an approved secret management system.

The environment template must not contain real credentials.

Application database credentials must remain separate from migration and administrative credentials.

### Static Type Checking

The Pydantic Mypy plugin is configured in backend/pyproject.toml:

```toml
[tool.mypy]
plugins = ["pydantic.mypy"]
```

The plugin supports static analysis of Pydantic models and BaseSettings initialization behaviour.

Mypy verification completed successfully with no reported issues across four source files at the configuration implementation checkpoint.

## Automated Testing and Quality Verification

The configuration test suite is implemented in:

backend/tests/test_config.py

### Configuration Test Coverage Areas

| Test Category | Passing Tests |
|---|---:|
| Database URL validation | 8 |
| Server port boundary validation | 6 |
| Database connection pool size validation | 4 |
| Maximum overflow validation | 3 |
| Default configuration | 1 |
| Environment variable configuration | 2 |
| Temporary dotenv file loading | 1 |
| Secret masking | 1 |
| Settings caching | 1 |
| Total | 27 |

The tests use dummy database URLs, temporary environment files, and isolated environment variables. They do not require a running PostgreSQL instance.

### Previously recorded quality results (not rerun)

| Quality Check | Result |
|---|---|
| Configuration tests | 27 passed |
| Health endpoint test | 1 passed |
| Complete backend test suite | 28 passed |
| Test pass rate | 100% |
| Ruff linting | Passed |
| Ruff formatting | 6 files verified |
| Mypy | No issues across 4 source files |
| Installed dependency compatibility | 38 packages compatible |
| Dependency lockfile verification | Passed |
| Deprecation warnings | 1 |

The latest recorded complete test execution finished in 0.67 seconds.

These results describe the configuration implementation checkpoint. They do not establish complete application correctness, code coverage, production readiness, or database performance.

### Verification Commands

Execute the following commands from the backend directory:

```cmd
uv run --offline --no-sync ruff check src tests
uv run --offline --no-sync ruff format --check src tests
uv run --offline --no-sync mypy src
uv run --offline --no-sync pytest -v
uv pip check
uv lock --check --offline
```

### Known Technical Debt

The FastAPI health endpoint test currently produces a Starlette deprecation warning related to HTTPX integration.

All existing tests continue to pass. The testing dependency migration must be evaluated against the installed FastAPI and Starlette versions before changing dependencies.

Additional outstanding verification includes:

- SQLAlchemy engine connectivity.
- Connection pooling behaviour under concurrent workloads.
- Database transaction and rollback behaviour.
- Database readiness checks.
- Migration reproducibility.
- Tenant isolation and authorization enforcement.
- Code coverage measurement.
- Security vulnerability assessment.
- Performance and resource consumption benchmarks.

## Next Implementation Phase

The previously proposed next slice concerns the application database layer. Phase 02.11 authorizes documentation only; no item below is currently authorized for implementation.

Planned implementation sequence:

1. SQLAlchemy engine configuration.
2. Database connection pooling.
3. Database session lifecycle management.
4. PostgreSQL integration tests.
5. Database readiness endpoint.
6. SQLAlchemy ORM models.
7. Alembic database migrations.
8. Pipeline registry REST APIs.

The owner-led independent implementation policy remains applicable. Each major component should be understood, implemented, tested, reviewed separately; commits require explicit authorization.

No production deployment, production performance, or complete platform functionality is claimed at this stage.
## Phase 02.11 file review (2026-12-21)

**Verified observations:** health endpoint, settings/test files, dependency manifest/lock and Compose/bootstrap are present. **Unverified in this review:** installed runtime/package versions, live services, connectivity, prior test counts/timings and permission-test outcomes. No tests/services/migrations were executed. Historical assessment claims do not override this boundary.

API settings default to 8100; Compose publishes host 55432 to PostgreSQL container 5432. Settings are not wired into the health entrypoint. See [security findings](security-model.md) for template naming/secret issues and default-grant limitations. SQLAlchemy lifecycle, tenant tables, authentication/authorization, scoped ingestion and RLS are missing.

## Latest Phase 02 checkpoint — supersedes historical implementation status

The [final report](phase02-review.md) and [development status](development-status.md) record executed current results: 109 tests passed with no skips, including all 26 PostgreSQL cases; Ruff/mypy/package/lock checks passed; both databases at 0001_foundation with verified schema/privileges; live in-process API readiness passed. The root configuration discrepancy was the prefixed migration key versus stale bare alias; the shared loader now handles both with tested precedence. Early schema reflection initialization was corrected without permission or DDL workarounds.

Only the approved disposable database setup and non-destructive development upgrade ran. No owner .env/password changes, package installs, development downgrade, volume removal, global role changes, commits or pushes. Earlier version/test counts in this environment document are historical. No Phase 03 implementation or production/isolation claim.
