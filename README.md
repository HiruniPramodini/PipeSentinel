# PipeSentinel

**AI-Powered Data & ML Pipeline Reliability Platform**  
**Detect. Diagnose. Resolve.**

PipeSentinel is a planned lightweight, self-hosted platform for investigating the reliability of data and machine learning pipelines. It will connect execution events, data checks, statistical monitoring, model outcomes, and incident evidence in one understandable workflow.

**Current status: Phase 01A documentation foundation. No application, SDK, detectors, dashboard, deployment configuration, or CI workflow is implemented. No compatibility tests or benchmarks have been run.** The title describes the intended product; AI investigation is planned for v0.5.

## Intended users and approach

The initial user is a single engineer operating local batch pipelines. The project also serves as an undergraduate learning and portfolio project: each major decision should be explainable, reproducible, and supported by evidence.

Accepted direction:

- Monorepo with a modular monolith backend.
- FastAPI, PostgreSQL, SQLAlchemy, and Alembic; exact versions remain unselected.
- Batch-first checks and a database-backed background work queue.
- Deterministic detection and statistical baselines before AI investigation.
- Explicit integration contracts and domain-independent platform modules.
- Local-first, single-operator deployment and human-approved remediation.
- A separate synthetic retail demand forecasting demonstration; optional, isolated Airflow.

Python 3.12 and 3.13 will be compared in Phase 01B. The installed Windows Python 3.13 must be preserved. React/TypeScript, Pandas/Pandera, SciPy/scikit-learn/XGBoost, MLflow, and LangGraph/Gemini are proposed technologies for their relevant later milestones, not verified dependency combinations.

## Planned releases

| Release | Intended outcome |
|---|---|
| v0.1 Pipeline Monitoring | Validated run events, failure/freshness checks, persisted evidence, minimal incident view |
| v0.2 Data Reliability | Quality rules, schema comparison, dataset profiles, controlled data failures |
| v0.3 ML Intelligence | Evaluated anomaly and drift methods; reproducible experiment comparison |
| v0.4 Model Observability | Forecast baselines, delayed actuals, performance monitoring, MLflow references |
| v0.5 Agentic Investigation | Optional evidence-grounded AI investigation with bounded read-only tools |
| v1.0 Professional Public Release | Reproducible onboarding, release evidence, operational documentation and reviewed licensing |

An initial working v0.1 in approximately one to two weeks is a **provisional target**, dependent on environment access and scope. No release has shipped. See the [roadmap](docs/roadmap.md) for gates and longer-term estimates.

## Documentation and learning path

1. [Product requirements](docs/product-requirements.md): problems, scope, release gates, and measurable acceptance targets.
2. [System architecture](docs/system-architecture.md): boundaries, evidence flow, queue, persistence, and responsibilities.
3. [ML design](docs/ml-design.md): experiment methodology, baselines, evaluation, and limitations.
4. [Development environment](docs/development-environment.md): observations, access limitations, and Phase 01B plan.
5. [Competitive analysis](docs/competitive-analysis.md): source-backed engineering inspiration and limits of comparison.
6. [Architecture decisions](docs/adr/0001-monorepo.md): monorepo, [modular monolith](docs/adr/0002-modular-monolith.md), [runtime](docs/adr/0003-python-runtime.md), and [batch-first](docs/adr/0004-batch-first.md).
7. [Contributor and agent guidance](AGENTS.md): scope, engineering discipline, and mentoring expectations.

## Repository structure

Today the repository contains documentation, `.gitignore`, and a configuration example. The target structure below is a plan; application directories are intentionally absent.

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

There is no runnable quick start yet. Read the environment assessment before making setup changes. `.env.example` documents intended names only and is not consumed by an application. Do not start containers or install dependencies as part of Phase 01A.

## License and project claims

Apache-2.0 is the preferred license candidate. No `LICENSE` file has been added and no license grant should be assumed from this preference. License selection and third-party notices require review before public release.

PipeSentinel is inspired by engineering concepts from Monte Carlo, Arize AI, Evidently, MLflow, OpenTelemetry, and OpenLineage. It is not affiliated with those projects or vendors, does not copy proprietary implementations, and makes no verified competitive performance claim.
