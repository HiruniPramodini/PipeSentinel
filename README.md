# PipeSentinel

**AI-Powered Data & ML Pipeline Reliability Platform**  
**Detect. Diagnose. Resolve.**

PipeSentinel is a planned production-oriented reliability platform for organizations operating data and machine learning pipelines. It will connect existing pipelines through a REST API and Python SDK, monitor reliability, investigate incidents using verifiable evidence, and manage human-approved recovery workflows. Self-hosted deployment is the initial direction; hosted SaaS is a potential future deployment model.

**Current status: Phase 02 foundation verified locally; awaiting owner completion review.** Both development and isolated test databases are at `0001_foundation` with nine ORM tables plus Alembic version state. The complete suite passes **109 tests**, including all **26 PostgreSQL integration cases**, with no skips. Engine/session lifecycle, liveness/readiness and restricted current table grants are verified within this local scope. Authentication, RBAC and RLS remain unimplemented; tenant isolation and production readiness are not established. See the [Phase 02 review](docs/phase02-review.md). Phase 03 has not begun.

## Intended users and approach

The first working release targets one local operator and a bootstrap workspace. The final product targets organization administrators, pipeline/data engineers, ML engineers, and incident responders. Tenant identity and authorization boundaries must be designed from the foundation; complete organization and identity workflows arrive later. Early local operation is not proof of safe multi-tenant deployment.

The owner is the primary developer. Significant practical work follows **LEARN FIRST**, **DO IT YOURSELF**, **GUIDED SUPPORT**, **CODEX ASSISTED**, **REVIEW AND VERIFY**, and **INTERVIEW READY**, as defined in [AGENTS.md](AGENTS.md). The owner attempts implementation before receiving a complete solution unless explicitly requested.

Accepted direction:

- Monorepo with a modular monolith backend.
- FastAPI, PostgreSQL, SQLAlchemy, and Alembic; dependency files and local PostgreSQL integration are verified for the current foundation.
- Batch-first checks and a database-backed background work queue.
- Deterministic detection and statistical baselines before AI investigation.
- Explicit integration contracts and domain-independent platform modules.
- Versioned REST API and telemetry contracts, tenant-aware data ownership, and synchronous SQLAlchemy/Psycopg access initially.
- Local-first, single-operator initial deployment; future organization workflows and human-approved remediation.
- A separate synthetic retail demand forecasting demonstration; optional, isolated Airflow.

The project retains Python 3.13; current checks ran on 3.13.18. Python 3.12 remains a fallback requiring separate verification. uv manages the existing backend environment; local PostgreSQL 18 infrastructure is present. Current executed checks are in the Phase 02 review; historical checkpoints remain in the environment document. Future combinations require their own verification. Preserve the existing Windows Python installation. React/TypeScript, Pandas/Pandera, SciPy/scikit-learn/XGBoost, MLflow, and LangGraph/Gemini remain candidates for later milestones, not verified combinations. See [dependency policy](docs/dependency-policy.md).

## Planned releases

| Release | Intended outcome |
|---|---|
| v0.1 Pipeline Monitoring | Tenant-aware registration, scoped ingestion, durable run/retry/duration/freshness checks, minimal incident workflow |
| v0.2 Data Reliability | Quality rules, schema comparison, dataset profiles, controlled data failures |
| v0.3 ML Intelligence | Evaluated anomaly and drift methods; reproducible experiment comparison |
| v0.4 Model Observability | Forecast baselines, delayed actuals, performance monitoring, MLflow references |
| v0.5 Lineage and Agentic Investigation | Lineage, impact, correlation, optional evidence-grounded AI with bounded read-only tools |
| v0.6 Frontend Workflows | Complete operator interface, accessible and responsive investigation workflows |
| v0.7 Organizations and Identity | Organization management, authentication, RBAC and tenant-isolation gates |
| v0.8 Integrations | Notifications, historical reporting and integrations |
| v0.9 Production Hardening | Security, performance, recovery and operational evidence |
| v1.0 Public Release | Fully functional within documented limits, reproducible deployment and reviewed licensing |
| v2.0 Proposed Direction | Justified streaming/scaling and approved automated remediation |

An initial working v0.1 in approximately one to two weeks is a **provisional target**, dependent on environment access and scope. No release has shipped. See the [roadmap](docs/roadmap.md) for gates and longer-term estimates.

## Documentation and learning path

1. [Product requirements](docs/product-requirements.md): problems, scope, release gates, and measurable acceptance targets.
2. [System architecture](docs/system-architecture.md): boundaries, evidence flow, queue, persistence, and responsibilities.
3. [ML design](docs/ml-design.md): experiment methodology, baselines, evaluation, and limitations.
4. [Development environment](docs/development-environment.md): file evidence, recorded checkpoints and remaining verification.
5. [Competitive analysis](docs/competitive-analysis.md): source-backed engineering inspiration and limits of comparison.
6. [Architecture decisions](docs/adr/0001-monorepo.md): monorepo, [modular monolith](docs/adr/0002-modular-monolith.md), [runtime](docs/adr/0003-python-runtime.md), and [batch-first](docs/adr/0004-batch-first.md).
7. [Contributor and agent guidance](AGENTS.md): scope, engineering discipline, and mentoring expectations.
8. [Security model](docs/security-model.md), [API contracts](docs/api-contracts.md), [testing strategy](docs/testing-strategy.md), [operations](docs/operations.md), and [dependency policy](docs/dependency-policy.md): distinct production-foundation requirements.
9. Additional ADRs: [dependency workflow](docs/adr/0005-dependency-management.md), [synchronous database access](docs/adr/0006-synchronous-database-access.md), and [tenant-aware architecture](docs/adr/0007-tenant-aware-architecture.md).

## Repository structure

The repository contains backend health/configuration code, tests, dependency files and local PostgreSQL infrastructure as well as documentation. The broader structure below remains a target, not a feature inventory.

```text
backend/                      API, application modules, migrations, backend tests
frontend/                     React/TypeScript operator interface
sdk/python/                   Small versioned producer client and contract tests
examples/retail-demand/        External demo orchestration and controlled failures
experiments/forecasting/       Forecast baselines and candidate comparisons
experiments/anomaly_detection/ Detector comparison, including Isolation Forest
experiments/drift_detection/   Statistical shift experiments
evaluation/                   Shared scenario manifests, scoring, held-out protocols
infra/                        Scoped Compose configuration and deployment support
tests/                        Cross-component contract and end-to-end tests
docs/                         Requirements, architecture, research plan, ADRs
.github/workflows/            Future automated checks
```

The platform must not depend on retail code. Experiments inform decisions but are not imported into production by default. Evaluation defines how results are judged; it is distinct from exploratory notebooks.

## Getting started

There is no complete product quick start. The template contains placeholders; root `.env` remains ignored and unchanged. Canonical database keys are `PIPESENTINEL_DATABASE_URL` and `PIPESENTINEL_MIGRATION_DATABASE_URL`, with bare legacy aliases retained. Same-source canonical keys win; process environment still overrides dotenv. Alembic and the test runner share the loader.

From `backend`, a future authorized loopback launch can use `uv run --offline --no-sync uvicorn pipesentinel.api.main:app --app-dir src --host 127.0.0.1 --port 8100`. No network API server was started during verification. The native `python -m pipesentinel` runner needs an importable src package/PYTHONPATH; no editable install was performed. Read the [approved database scope](docs/phase02-database-approval.md) before operational changes; the setup database already exists and its creation script must not be blindly rerun. Stop at owner review before Phase 03.

## License and project claims

Apache-2.0 is the preferred license candidate. No `LICENSE` file has been added and no license grant should be assumed from this preference. License selection and third-party notices require review before public release.

PipeSentinel is inspired by engineering concepts from Monte Carlo, Arize AI, Evidently, MLflow, OpenTelemetry, and OpenLineage. It is not affiliated with those projects or vendors, does not copy proprietary implementations, and makes no verified competitive performance claim.

Proposed organization-based SaaS ownership and workspace permissions: [database design](docs/database-design.md), [ADR 0008](docs/adr/0008-organization-saas-model.md) and [development status](docs/development-status.md). Initial operation remains local; hosted/shared access is gated on security evidence.
