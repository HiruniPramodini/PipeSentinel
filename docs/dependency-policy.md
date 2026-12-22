# Runtime and dependency policy

Status: Python 3.13.18/uv 0.13.13 verified. Phase 03.02 approved and locked PyJWT 2.15.1 with cryptography 51.0.1; an isolated resolution against the full runtime and development dependency ranges and RS256/JWK smoke checks passed. The locked packages were synchronized into the backend environment. Other optional combinations remain unverified.

## Decision boundaries

Accepted architecture: monorepo, modular monolith, batch-first, deterministic evidence, tenant-aware ownership, versioned contracts, PostgreSQL durable work and synchronous SQLAlchemy/Psycopg. These decisions do not imply every candidate package combination works.

Approved for compatibility evaluation: Python 3.13 leading, Python 3.12 fallback; uv preferred; FastAPI, Uvicorn, Pydantic, Pydantic Settings, SQLAlchemy, Alembic, Psycopg, PostgreSQL 18, Pytest, HTTPX, Ruff and mypy. Select patched exact versions only after reviewing metadata, release notes, licenses, resolution and meaningful tests. Do not copy the assessment's observed versions into a lockfile as a claimed verified stack.

## Workflow and alternatives

Phase 03.02 adds `PyJWT[crypto]>=2.15.1` to backend runtime dependencies. The resolved lock contains PyJWT 2.15.1 and cryptography 51.0.1. The isolated check exercised Python 3.13.18 imports, RSA RS256 sign/verify, wrong audience/issuer and expiry rejection, public JWK loading, and `uv pip check` across the project runtime and development dependency ranges. This verifies the tested dependency combination, not OIDC provider integration or all deployment platforms.

A virtual environment isolates installed packages. A resolver chooses mutually allowed versions. A lock records the chosen dependency graph/artifacts; synchronization installs the intended environment. Industry practice combines these with tests and reviewed upgrades. A lock cannot prove correctness, security or reproducibility of external services/images.

| Workflow | Advantages | Limitations and fit |
|---|---|---|
| pip + venv | Standard fundamentals and minimal tooling | Requires an explicit lock/hash/update policy; useful underlying knowledge |
| pip-tools | Transparent compiled requirements and synchronization | Interpreter/platform markers need care; viable fallback |
| Poetry | Integrated environment, packaging and lock workflow | Different configuration/tooling surface; viable alternative |
| uv | Unified project, environment, resolution and locking workflow | Pin/review the tool; automatic lock/sync/runtime downloads require deliberate control; preferred candidate |

Proposed workflow: use standard `pyproject.toml` metadata, commit `uv.lock`, pin the uv tool version in CI/builds, use locked synchronization, and review dependency upgrades as focused changes. Disable automatic Python downloads until runtime provisioning is explicitly authorized. Export requirements only for a consumer needing them; do not maintain a conflicting second source of truth. Document tool commands against the selected uv version.

## Proposed manifests and environment separation

Backend metadata should declare runtime dependencies, explicit Python constraint and an installable `src` package with a separately reviewed build backend. Development groups: `test` (Pytest/HTTPX, coverage where justified), `lint` (Ruff), `typing` (mypy). Configure test discovery/markers and typed application boundaries. Exact pins/ranges and build backend remain unresolved; do not create placeholder implementation files now.

During comparison, proposed interpreter constraint is `>=3.12,<3.14`; after selection, initially narrow to the tested minor and record exact patch/image. A broad constraint is a support promise only when its matrix is tested. Preserve existing Windows Python 3.13. Do not reinstall or modify global PATH/settings.

Use separate environments/manifests/locks for backend, optional Airflow demo, research experiments and independently executed AI components. A monorepo need not be one uv workspace with a single global resolution. Package the future SDK separately with supported dependency ranges; a library consumer should not inherit the backend's entire lock.

If an optional AI package is imported by the backend worker, resolve/test it in that worker environment too. Separate manifest files alone do not isolate running code. Do not introduce a service boundary merely to avoid resolving dependencies.

## Minimal core and deferred candidates

FastAPI exposes versioned HTTP contracts; Uvicorn serves ASGI; Pydantic validates inputs; Settings validates configuration. SQLAlchemy/Psycopg implement transactions and bounded pooling; Alembic versions schemas. Pytest/HTTPX verify behavior; Ruff and mypy cover different static concerns. Start with narrow required packages rather than broad optional extras. Do not add an async driver, Redis or Celery by default.

Pandas/Pandera and numerical libraries follow data/ML milestones. MLflow is for reproducible external experiments. LangGraph/Gemini and provider abstraction follow v0.5 evidence requirements. S3 storage, Parquet, DuckDB, pgvector, SHAP, Evidently, frontend libraries, Kafka, cloud tooling and Kubernetes each require a distinct requirement and adoption rationale. Evaluate maintainability, compatibility, security, license obligations, resource use, cost and operational complexity before adoption.

## Compatibility evidence and supply chain

For both runtime candidates record exact versions, OS/architecture, official Python support, wheel filenames/tags, transitive constraints, resolver output, installation/import results, migrations and smoke/integration outcomes. Recheck exact-version documentation. Windows and Linux need their own checks; source builds need explicit justification. Metadata/wheels alone are not verification.

Use reviewed package indexes, hashes/lock integrity, credential redaction and pinned build inputs. Review dependency and bundled-library licenses, including Psycopg binary components; do not assume every package is MIT or that project license preference grants third-party rights. Scan dependencies/images when artifacts exist; triage findings with owner and expiry. Define regular patch review and runtime end-of-support migration before release. No scanner or upgrade automation is configured now.

Reference material reviewed in the preceding 2026-12-09 assessment (not re-executed compatibility evidence): [uv locking](https://docs.astral.sh/uv/concepts/projects/sync/), [uv CLI](https://docs.astral.sh/uv/reference/cli/), [pip-tools](https://pip-tools.pypa.io/en/stable/), [Poetry](https://python-poetry.org/docs/), [venv](https://docs.python.org/3/library/venv.html), [Python lifecycle](https://devguide.python.org/versions/), [PostgreSQL lifecycle](https://www.postgresql.org/support/versioning/). Exact versions must be rechecked during authorized evaluation.

## Historical inventory learning exercise (not current setup authorization)

**LEARN FIRST:** explain PATH versus installation, environment versus runtime, constraint versus lock, and wheel versus source distribution. **DO IT YOURSELF:** after approval, perform a read-only inventory from the working Windows CMD session: executable paths/versions, Docker context and summarized resource usage, without exposing environment secrets or changing resources. Acceptance: record shell, commands, safe outputs and inaccessible items; explain the discrepancy without reinstalling or bypassing permissions. Submit results and wait for **REVIEW AND VERIFY** before creating an environment. Package installation is a later separately authorized task. **INTERVIEW READY:** explain why a successful solver and a lockfile still require integration tests.

**Historical Phase 02.11 note:** that documentation checkpoint did not rerun compatibility/integration checks. It is superseded by the executed [Phase 02 report](phase02-review.md): current local backend and PostgreSQL gates pass; optional combinations/security and production gates remain separate. Stop at owner review before Phase 03.

**Current Phase 02 evidence:** existing Python 3.13.18 environment and uv 0.13.13 used without dependency installation or lock changes. `uv pip check` reports 38 compatible installed packages; `uv lock --check --offline` succeeds (39 resolved packages). No new runtime dependencies. See [Phase 02 review](phase02-review.md); these checks do not establish optional ML/AI compatibility.
