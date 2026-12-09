# System architecture

Status: accepted architectural direction with proposed implementation details. Reviewed 2026-12-09. Nothing in this design is implemented yet.

## Boundaries and deployment

PipeSentinel is the observer, not the pipeline scheduler. The external retail demonstration generates synthetic data, trains/executes forecasts, and injects failures. It reports observations through a versioned contract. Retail entities must not become required platform concepts.

The accepted backend is a modular monolith: one codebase and release unit with internal domain boundaries. The API and worker may be separate processes from the same image. This is still a modular monolith, not independent microservices. PostgreSQL stores durable state. React/TypeScript is the proposed operator interface; v0.1 should use the smallest useful interface rather than a broad dashboard.

```mermaid
flowchart LR
    Producer[External batch pipeline] --> Client[Optional Python SDK]
    Client --> API[FastAPI ingestion]
    API --> DB[(PostgreSQL evidence and work)]
    DB --> Worker[Background checks]
    Worker --> Findings[Findings and incident correlation]
    Findings --> DB
    UI[Operator interface] --> API
    AI[Optional v0.5 diagnosis] --> Evidence[Bounded evidence services]
    Evidence --> DB
    AI --> Review[Human review]
```

The SDK is a convenience client, not the source of truth for validation. Producers may use HTTP directly. Versioned request/response models and contract tests prevent accidental incompatibility. OpenTelemetry and OpenLineage adapters remain future work, not supported protocols.

## Module ownership

| Module | Responsibilities and owned records | Does not own |
|---|---|---|
| Registry/lineage | Asset identity, pipeline/dataset/model metadata, ownership, declared dependency edges | Pipeline scheduling or inferred causality |
| Ingestion | Contract versions, observation provenance, deduplication, validation outcomes | Statistical interpretation |
| Run monitoring | Run/attempt state, failure and freshness checks, expected schedule policies | External task execution |
| Data monitoring | Profile checks, schema baselines, quality rules, metric anomaly results | Retail-specific transformations |
| ML monitoring | Reference windows, drift, predictions/actuals, performance windows | Automatic training/deployment |
| Incidents | Finding groups, severity policy, lifecycle, evidence links, audit trail | Fabricating root causes |
| Diagnosis | Evidence snapshots, hypotheses, cited reports, recommendations and review records | Unrestricted SQL, shell access, or remediation execution |
| Platform services | Configuration, persistence primitives, queue mechanics, health and logging | Domain decisions hidden in a generic utility layer |

Each module owns its writes and exposes explicit application services. Start with one PostgreSQL database, clear table ownership, and transactions where necessary. Other modules use public services or read projections rather than arbitrary cross-module mutations. Separate schemas/databases are alternatives, not an initial requirement.

## Proposed contracts and records

Use opaque stable IDs, not display names, for references. Initial observation envelope candidates: `contract_version`, `source_id`, `event_id`, `asset_id`, `run_id`, `attempt_id`, `event_type`, `occurred_at`, and typed payload. Server adds `received_at`, integrity metadata, and durable receipt identity. Field spelling and endpoint paths are not finalized.

Use a uniqueness constraint on source/event ID. An identical replay returns the original receipt; conflicting reuse is rejected. Distinguish attempts so a successful retry does not erase an earlier failure. Define allowed run transitions and late-event reconciliation explicitly. Invalid input is rejected; accepted-but-unprocessable work remains inspectable.

Proposed record families: assets/lineage, runs/attempts, observations, profile/schema versions, check configurations/results, findings, incidents/finding links, work items, diagnosis reports, and audit events. SQLAlchemy provides persistence mappings; Alembic records schema evolution. PostgreSQL constraints enforce identity and relationships. JSON payloads may preserve validated variable evidence but should not replace all typed columns.

## Database-backed work queue

What: durable work items stored with application data. Why: accepted observations must not disappear when an API process exits. How: persist the observation and its work item in the same database transaction; acknowledge only after commit. A worker claims due work transactionally, uses a bounded lease, computes results, and commits idempotent effects. Expired leases allow recovery after interruption.

Proposed states: pending, leased, succeeded, retryable failure, terminal failure. Track attempts, next-eligible time, lease expiry, and error category. Use bounded backoff and expose exhausted work. Result identity should include observation/check/configuration version. Computation should not hold a long database lock. Acknowledge at-least-once processing; prevent duplicate effects using constraints and transactional completion.

Industry use: this pattern is useful when a single application needs reliable asynchronous work without a separate broker. Alternatives: in-process background tasks (simpler but not durable), Redis/Celery or a broker (richer operations but another service), and workflow engines (more orchestration capability). PostgreSQL polling consumes resources and needs careful leases, retries, and monitoring; revisit it when measured throughput or scheduling needs justify change.

## Time, lineage, and correlation

Store timestamps in UTC, retaining event and receipt time separately. Freshness requires an expected schedule, timezone, grace period, and last expected successful batch. An event-time watermark or explicit lateness policy will control reconciliation. A worker being delayed must be distinguished from a producer being late.

Start with declared asset-level lineage and deterministic correlation: shared run/attempt, upstream/downstream edges, time proximity, and failure signature. Preserve the rule and evidence for every grouping. Avoid collapsing unrelated concurrent incidents. A proposed root-cause candidate is a hypothesis; lineage and time association do not prove causation.

## Safety, resources, and observability

Initial scope is local-first and single operator. Bind to localhost; the exact producer credential approach is unresolved before any network exposure. Bound payloads and execution time, redact logs, and avoid raw dataset retention by default. UI, configuration, and prompts must not expose credentials. Retention and deletion policy require a later concrete design.

Use scoped Compose project resources when authorized; do not attach unrelated volumes/networks. Airflow remains in an optional isolated environment. MLflow is optional for the external demonstration, with separate metadata ownership; sharing a database server would still require distinct databases/roles. Do not provision these now.

Operational signals should include ingestion failures, queue age, lease recovery, check duration/errors, incident volume, and AI request outcomes. A health endpoint alone is insufficient: distinguish process liveness from dependency readiness. Instrumentation and resource limits are planned, not measured.

See [environment assessment](development-environment.md), [acceptance criteria](product-requirements.md), and [ML design](ml-design.md).
