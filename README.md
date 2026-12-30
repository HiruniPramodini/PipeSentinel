# PipeSentinel

**Intelligent Data Pipeline Reliability & Observability Platform**
**Detect. Diagnose. Resolve.**

PipeSentinel is designed to help data and ML teams understand when a pipeline stops producing trustworthy outputs, gather the evidence needed to investigate, and coordinate a human-approved response. It observes pipelines operated by existing schedulers; it does not replace Airflow, cloud ETL, or other orchestration engines.

> **Project status — Phase 03 security foundation implemented; final security gates remain.** The repository contains bearer-token verification, internal account/organization services, organization and workspace action assessments, and focused tests. Phase 03.03 and 03.04 retain their scoped owner acceptance. Workspace PostgreSQL verification is pending separately gated runtime SELECT privileges. Provider-specific human-subject validation, multi-process JWKS refresh coordination, and deployment/proxy log-redaction evidence also remain open. Phase 04 product implementation has not started. No production readiness or tenant-isolation claim is made; see [development status](docs/development-status.md) and [security model](docs/security-model.md).

The requested [Launchpad README reference](https://github.com/SihanUdayaratna03/launchpad/blob/main/README.md) was not accessible through the available web reader during this work. Its contents and assets were not inspected or used; this design is based on PipeSentinel's local source-of-truth documents.

![PipeSentinel hero: pipeline signals, evidence, and operator review](docs/assets/pipesentinel-hero.svg)

## The reliability problem

A scheduler can report a successful run while its output is incomplete, stale, malformed, or statistically unusual. Failures may surface downstream as broken forecasts or misleading dashboards, while clues remain scattered across logs, data checks, model metrics, and pipeline history.

PipeSentinel's intended role is a shared reliability layer: producers report versioned observations; deterministic checks turn observations into findings; related findings can be investigated as incidents with their evidence and provenance. Optional AI may help explain collected evidence later, but it is not the authority for deterministic checks and cannot autonomously change customer pipelines.

![Illustrative ecosystem showing monitored sources and teams around PipeSentinel](docs/assets/product-ecosystem.svg)

## What it will do

| Capability | Intended behavior | Status |
|---|---|---|
| Pipeline and asset registry | Track pipeline, dataset, model and ownership metadata | Planned |
| Execution reliability | Evaluate start, success, failure, retry, duration and freshness signals | Planned |
| Data quality | Check missingness, ranges, uniqueness, schema and batch profiles | Planned |
| Metric anomaly detection | Compare interpretable baselines and candidate ML detectors on held-out scenarios | Planned |
| Model observability | Relate predictions to delayed actuals and track drift and performance | Planned |
| Incidents and evidence | Group findings, preserve evidence references, and support investigation | Planned |
| AI-assisted investigation | Summarize cited evidence, report uncertainty, and require human review | Future, v0.5 |
| Operator interface and integrations | Provide incident workflows and scoped notifications | Future, v0.6–v0.8 |
| Database foundation | Configuration, engine/session lifecycle, ORM models, migrations and local verification | Phase 02 accepted within its local scope; Phase 03 workspace SELECT scope remains unapplied |

The releases are gates rather than promises of capability today. The core reliability MVP spans v0.1–v0.4; see the [product requirements](docs/product-requirements.md) and [roadmap](docs/roadmap.md).

## How the intended workflow fits together

An external orchestrator continues to run customer pipelines. A producer (direct HTTP or a future SDK) reports a versioned event such as a run completion, profile summary, or prediction/actual observation. PipeSentinel validates and durably records it, schedules bounded checks, and exposes resulting findings for investigation. Tenant context must eventually come from verified credentials, not a caller-supplied tenant header.

![Pipeline lifecycle from registration through human-reviewed resolution](docs/assets/pipeline-lifecycle.svg)

The proposed API/worker share a modular monolith codebase and PostgreSQL database. They may run as separate processes. Internal modules retain write ownership; this is not a collection of independently deployed microservices. A PostgreSQL-backed work queue is accepted direction, but queue processing and ingestion are not implemented yet.

![Target modular monolith architecture, with current and future components distinguished](docs/assets/system-architecture.svg)

### Example: an e-commerce batch goes stale

In a future demonstration, an external ETL job combines orders, payments, inventory, and customer data. If a late or incomplete batch leaves a dashboard stale, PipeSentinel could detect missed freshness or abnormal batch metrics, link findings to run and profile evidence, and notify an operator. Retail is an illustrative scenario; retail concepts do not belong in the platform core.

![Illustrative synthetic e-commerce pipeline incident storyboard](docs/assets/ecommerce-use-case.svg)

## Data quality, anomaly detection, and forecasting

Data quality checks answer questions such as “did nulls or duplicates increase?” or “did this batch's schema change?” These are distinct from anomalies in a time series such as row count or execution duration. A distribution shift is also not proof of degraded model performance; performance requires joined predictions and actual labels, which may arrive late or be absent.

![Illustrative quality checks over synthetic records; no product measurements](docs/assets/data-quality-monitoring.svg)

The research plan compares fixed thresholds, Z-score, interquartile range, median absolute deviation, Isolation Forest, and Local Outlier Factor. Training and scaling must use prior history only; insufficient history must be reported as insufficient rather than normal. Selection depends on held-out precision, recall, false alerts, delay, cost, and explanation quality. No detector has been selected and there are no PipeSentinel model results.

![Synthetic anomaly-detection series with illustrative bounds and injected events](docs/assets/anomaly-detection.svg)

Forecasting is another planned experiment. It will compare chronological splits and a seasonal-naive baseline before more complex candidates. The shaded interval below is illustrative uncertainty, not a trained PipeSentinel forecast or SLA measurement.

![Synthetic planned-capability forecast with uncertainty and an illustrative SLA boundary](docs/assets/predictive-reliability.svg)

## Evidence-first AI and MLOps

The intended investigation path first collects deterministic findings, run/profile history, schema changes, and declared lineage. A later optional AI component may rank hypotheses and produce explanations that cite evidence IDs, state uncertainty, and invite human review. It must use bounded read-only evidence services, redaction, explicit provider configuration, and abstention when evidence is weak. It must not execute remediation or become required for core ingestion and checks.

![Investigation board illustrating deterministic evidence before optional AI hypotheses](docs/assets/root-cause-analysis.svg)

The ML lifecycle below is a future process, not an existing model service. Evaluation manifests, chronological/held-out protocols, model registration, inference monitoring, and controlled retraining remain planned. MLflow is a candidate for experiment tracking; it is not currently integrated.

![Planned MLOps lifecycle from data collection through monitored feedback](docs/assets/mlops-lifecycle.svg)

## Data model and security boundaries

The initial ORM foundation has nine tables; the owner-accepted Phase 03.03 provisioning model adds a receipt table in the isolated test schema. Current source also defines workspace memberships and pipeline registry records. The broader observations, runs, findings, incidents, lineage, evidence, and work-item model is not implemented. The conceptual illustration separates those future entities from the current foundation and does not define finalized schemas for them.

![Current foundation entities and conceptual future reliability records](docs/assets/database-architecture.svg)

Bearer verification and internal identity/account/organization services are implemented. Organization and workspace action assessment services enforce explicit membership/grant evidence for their approved scopes, but protected resource routes and general writers are absent. Identity linking, lifecycle management, RLS, and tenant isolation remain incomplete. Composite database relationships can prevent invalid references but do not authorize reads. No public or shared deployment is approved until security and tenant-isolation gates pass.

![Planned layered organization, identity, authorization, and data-access boundaries](docs/assets/security-architecture.svg)

## Technology and architecture choices

| Area | Current evidence or accepted direction | Status / qualification |
|---|---|---|
| Backend | FastAPI, Pydantic settings, synchronous SQLAlchemy and Psycopg | Phase 02 foundation locally checked |
| Database | PostgreSQL; Alembic schema history | Local Phase 02 migration and integration evidence; PostgreSQL 18 is a candidate |
| Runtime and tooling | Python 3.13 leads; uv is preferred | Exact optional stack combinations are not all verified |
| Frontend | React and TypeScript | Candidate for a later operator UI; not present |
| Data / ML | Pandas, Pandera, SciPy, scikit-learn, XGBoost | Candidates for later data and ML milestones, not current backend dependencies |
| Experiments | Reproducible synthetic manifests and held-out evaluation; MLflow candidate | Planned |
| AI | LangGraph/Gemini candidates behind a bounded evidence interface | Planned, optional, and not integrated |
| Deployment | Local-first, scoped self-hosting direction | No production deployment; cloud provider and Kubernetes are not selected |

The modular monolith keeps deployment and transactions straightforward while leaving internal ownership explicit. Synchronous database access is accepted for the initial workload; async access, external brokers, streaming, and independent services need measured requirements before adoption. Full rationale is in [system architecture](docs/system-architecture.md) and the [ADRs](docs/adr/0001-monorepo.md).

## Deployment, operations, and delivery

Today’s verified boundary is local foundation work. The Compose PostgreSQL configuration and Phase 02 records describe scoped development/test database setup, not a supported product installation. API startup does not create schema or apply migrations. Do not rerun the one-time test database setup script described in the [approval record](docs/phase02-database-approval.md).

Future self-hosting needs controlled migrations, secret injection, TLS, tenant-scoped credentials, resource limits, backups, restore rehearsals, and reviewed operational runbooks. A managed SaaS deployment is only a possible model. Azure, Terraform, Kubernetes, Prometheus, Grafana, and OpenTelemetry have not been selected as implemented infrastructure.

![Conceptual deployment topology for local, self-hosted, and possible managed modes](docs/assets/deployment-architecture.svg)

CI/CD is not configured in this repository. The illustration marks proposed quality, security, migration, build, and release gates as planned.

![Planned CI/CD gates; no pipeline is currently configured](docs/assets/cicd-workflow.svg)

## Local repository and development status

```text
backend/                 FastAPI foundation, settings, ORM, Alembic, tests and scripts
  migrations/            Initial nine-table foundation revision and offline SQL
  src/pipesentinel/      API, platform/database, identity, integrations and registry
  tests/                 Unit tests and PostgreSQL integration tests
infra/docker/postgres/   Local PostgreSQL bootstrap and scoped test setup SQL
infra/docker/compose.yaml
docs/                    Architecture, requirements, decisions, operations and evidence
```

This is the actual repository shape, not the future product tree. There is no frontend, SDK package, experiment suite, ML model, worker, AI integration, or CI workflow yet. The verified evidence and limitations are listed in the [development status](docs/development-status.md) and [Phase 02 report](docs/phase02-review.md). A local health/readiness check is not product functionality or production readiness.

## Getting started

There is no complete product quick start yet. The repository contains a backend foundation and local PostgreSQL infrastructure, but not a fully installable product workflow. The owner’s `.env` is local configuration and must remain untracked; `.env.example` is a placeholder template. Review the [development environment](docs/development-environment.md), [operations](docs/operations.md), and [database approval record](docs/phase02-database-approval.md) before database operations.

The Phase 02 report records the exact checks already run, including **109 passed, no skips** in the final complete suite and **26 PostgreSQL integration cases**. Do not interpret that as a test command for arbitrary databases: the integration runner requires an explicit isolated database and schema-change consent. No dependency installation or network server start is implied by this README.

## Roadmap

The roadmap proceeds from monitoring and data reliability to evaluated ML, evidence-grounded investigation, operator workflows, identity, integrations, and production hardening. No dates or completion percentages are claimed.

![Roadmap milestones aligned to documented release phases](docs/assets/product-roadmap.svg)

## Visual asset guide

All artwork is original, repository-local SVG generated by [docs/generate_assets.py](docs/generate_assets.py); no external logo or image assets are used. SVG keeps diagrams and charts editable and allows GitHub to scale them cleanly. Synthetic illustrations are explicitly labeled and do not claim product measurements.

| Asset | Purpose |
|---|---|
| [Hero](docs/assets/pipesentinel-hero.svg) | Brand, product promise and signal motif |
| [Product ecosystem](docs/assets/product-ecosystem.svg) | Where PipeSentinel sits beside existing orchestrators and teams |
| [System architecture](docs/assets/system-architecture.svg) | Modular monolith boundary and current versus planned components |
| [Pipeline lifecycle](docs/assets/pipeline-lifecycle.svg) | Intended event-to-human-review journey |
| [E-commerce scenario](docs/assets/ecommerce-use-case.svg) | Synthetic incomplete batch and business impact |
| [Data quality](docs/assets/data-quality-monitoring.svg) | Illustrative quality check heatmap |
| [Anomaly detection](docs/assets/anomaly-detection.svg) | Synthetic metric series, range, spike and drop |
| [Forecast](docs/assets/predictive-reliability.svg) | Synthetic history, forecast uncertainty and illustrative boundary |
| [Investigation board](docs/assets/root-cause-analysis.svg) | Evidence and uncertainty before AI hypotheses |
| [Database model](docs/assets/database-architecture.svg) | Existing foundation versus conceptual future records |
| [Security layers](docs/assets/security-architecture.svg) | Planned tenant trust and authorization boundaries |
| [MLOps lifecycle](docs/assets/mlops-lifecycle.svg) | Planned evaluation and monitored feedback loop |
| [Dashboard concept](docs/assets/dashboard-concept.svg) | Clearly labeled planned interface design, not a screenshot |
| [Deployment](docs/assets/deployment-architecture.svg) | Local, future self-hosted and possible managed models |
| [CI/CD](docs/assets/cicd-workflow.svg) | Proposed release gates; workflow not configured |
| [Roadmap](docs/assets/product-roadmap.svg) | Documented milestones without dates or percentages |

| Milestone | Direction |
|---|---|
| v0.1–v0.2 | Pipeline monitoring, scoped ingestion, durable checks, data quality |
| v0.3–v0.4 | Held-out anomaly/drift evaluation and model observability |
| v0.5–v0.6 | Lineage and evidence-based investigation; operator frontend |
| v0.7–v0.8 | Organizations, identity, authorization, integrations and notifications |
| v0.9–v1.0 | Recovery, security, performance, reproducible deployment and release gates |
| Proposed v2.0 | Justified streaming/scaling and separately approved remediation automation |

## Related tools and project positioning

PipeSentinel's proposed scope overlaps parts of data observability, data quality, lineage, orchestration, and ML monitoring. The [competitive analysis](docs/competitive-analysis.md) is the source for researched comparisons. At a responsibility level, orchestration systems run jobs; data-quality libraries evaluate data; lineage standards describe relationships; experiment trackers record ML runs; observability products may combine multiple monitoring capabilities. PipeSentinel aims to connect reliability signals and investigation evidence across those boundaries. It does not claim feature parity, superiority, or verified performance against Monte Carlo, IBM Databand, Great Expectations, Evidently, OpenLineage, Airflow, or Azure Data Factory.

## Documentation

- [Product requirements and measurable future gates](docs/product-requirements.md)
- [System architecture and module ownership](docs/system-architecture.md)
- [Database design](docs/database-design.md) and [API contracts](docs/api-contracts.md)
- [Security model](docs/security-model.md) and [testing strategy](docs/testing-strategy.md)
- [ML design and evaluation plan](docs/ml-design.md)
- [Operations](docs/operations.md), [dependency policy](docs/dependency-policy.md), and [development environment](docs/development-environment.md)
- [Competitive analysis](docs/competitive-analysis.md) and [development status](docs/development-status.md)
- [Phase 02 verification report](docs/phase02-review.md) and [database approval/execution scope](docs/phase02-database-approval.md)
- [Roadmap](docs/roadmap.md), [contributor instructions](AGENTS.md), and [architecture decision records](docs/adr/0001-monorepo.md)

## Author, license, and claims

**Author:** [Hiruni Pramodini](https://github.com/HiruniPramodini). **Repository:** [HiruniPramodini/PipeSentinel](https://github.com/HiruniPramodini/PipeSentinel).

No `LICENSE` file exists. Apache-2.0 is a preference, not a granted license; do not assume this repository is licensed for reuse. PipeSentinel is an independent project and is not affiliated with the vendors or projects named above.
