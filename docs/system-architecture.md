# System architecture

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.

**Owner-approved 03.04 design, 2026-12-28:** [P1–P8](phase03-04-authorization-matrix.md) are accepted. Earlier owner/admin “manage non-owner members” wording is superseded: only owners may assign/remove administrator roles or mutate an existing administrator membership; admins manage current ordinary members only. Implementation is authorized for assessment and trusted resolution only, without new writers, directory output, routes, migrations or grants. Phase 03.04.1–03.04.7 are formally owner accepted within the assessment-only scope on 2026-12-28.

**Formal scoped acceptance, 2026-12-27:** the owner accepted [Phase 03.03](phase03-03-acceptance-review.md) based on preserved-cluster/volume recovery from 55432 to 15432, the reviewed test-only receipt/function migration and grants, 78 PostgreSQL passes and 353 full-suite passes with zero skips and passing static checks. This did not accept all Phase 03, production authentication/authorization or tenant isolation. At that checkpoint, the 03.04 matrix was still pending; it was later approved and scoped accepted on 2026-12-28 as recorded above. Historical evidence below retains its original scope/counts.

**2026-12-27 review gate:** [Activation preparation review](phase03-03-activation-preparation-review.md) records historical preparation authorization, the resolved workspace-policy conflict and deferred lifecycle scope. The owner has since confirmed explicit workspace grants for every human and deferred lifecycle adapters/linking/status work; see the [port-migration checkpoint](postgres-host-port-migration.md#accepted-owner-decisions). That preparation history does not authorize additional execution or later phases.

Status: accepted architecture with the Phase 02 foundation and scoped Phase 03 identity, organization and action-assessment services. The isolated test schema has the verified Phase 03.03 receipt table and actor-lock function. Workspace assessment code is implemented, but its runtime SELECT scope is unapplied; protected resource routes, scoped ingestion, workers and RLS remain absent. No tenant-isolation or production-readiness claim is made. See [development status](development-status.md).

## Boundaries and deployment

PipeSentinel is the observer, not the pipeline scheduler. The external retail demonstration generates synthetic data, trains/executes forecasts, and injects failures. It reports observations through a versioned contract. Retail entities must not become required platform concepts.

The accepted backend is a modular monolith: one codebase and release unit with internal domain boundaries. The API and worker may be separate processes from the same image. This is still a modular monolith, not independent microservices. PostgreSQL stores durable state. React/TypeScript is the proposed operator interface; v0.1 should use the smallest useful interface rather than a broad dashboard.

The accepted foundation also includes tenant-aware ownership, synchronous SQLAlchemy/Psycopg access, versioned REST/telemetry contracts, and deterministic evidence before AI. Python 3.13 leads compatibility evaluation, 3.12 is fallback, uv is preferred, and PostgreSQL 18 is a candidate. These approvals do not establish exact-version compatibility. The final product includes organization/team workflows and potential hosted SaaS; early deployment remains local and single operator until security gates pass.

```mermaid
flowchart LR
    Producer[External batch pipeline] --> Client[Optional Python SDK]
    Client --> Auth[Credential scope and tenant context]
    Auth --> API[FastAPI ingestion]
    API --> DB[(PostgreSQL evidence and work)]
    DB --> Worker[Background checks]
    Worker --> Findings[Findings and incident correlation]
    Findings --> DB
    UI[Operator interface] --> Auth
    AI[Optional v0.5 diagnosis] --> Evidence[Bounded evidence services]
    Evidence --> DB
    AI --> Review[Human review]
```

The SDK is a convenience client, not the source of truth for validation. Producers may use HTTP directly. Versioned request/response models and contract tests prevent accidental incompatibility. OpenTelemetry and OpenLineage adapters remain future work, not supported protocols.

### Workspace authorization architecture boundary

The owner-approved workspace policy now has a resolver-backed, read-only
assessment service. The service owns a fresh transaction and one bounded SELECT
per assessment; pipeline detail/list data joins the same statement snapshot as
the identity, membership, workspace and grant evidence. A pure action policy
returns an ephemeral result and discards private evidence. Workspace roles come
only from the persisted grant. The existing Phase 03.04 organization assessment
still does not query workspace tables. No HTTP route or writer exists under this
approval, and the application runtime cannot use the new service until its
separately gated SELECT grants are applied. A future mutation must re-resolve
evidence in its own transaction; locking and revocation-race semantics require a
separate writer design.

## Module ownership

| Module | Responsibilities and owned records | Does not own |
|---|---|---|
| Identity/workspaces | Proposed organizations, global users/OIDC identities, memberships and workspace grants; bootstrap identity unresolved | Permission inferred from caller-supplied tenant IDs |
| Integrations | Scoped producer credential lifecycle and source ownership; future connector/destination configuration | Unrestricted secret disclosure or arbitrary outbound access |
| Registry/lineage | Asset identity, pipeline/dataset/model metadata, ownership, declared dependency edges | Pipeline scheduling or inferred causality |
| Ingestion | Contract versions, observation provenance, deduplication, validation outcomes | Statistical interpretation |
| Run monitoring | Run/attempt state, failure and freshness checks, expected schedule policies | External task execution |
| Data monitoring | Profile checks, schema baselines, quality rules, metric anomaly results | Retail-specific transformations |
| ML monitoring | Reference windows, drift, predictions/actuals, performance windows | Automatic training/deployment |
| Incidents | Finding groups, severity policy, lifecycle, evidence links, audit trail | Fabricating root causes |
| Diagnosis | Evidence snapshots, hypotheses, cited reports, recommendations and review records | Unrestricted SQL, shell access, or remediation execution |
| Notifications/reporting | Future tenant-scoped reports, subscriptions, bounded delivery and export jobs | Cross-tenant data or unrestricted webhook destinations |
| Platform services | Configuration, persistence primitives, queue mechanics, health and logging | Domain decisions hidden in a generic utility layer |

Each module owns its writes and exposes explicit application services. Start with one PostgreSQL database, clear table ownership, and transactions where necessary. Other modules use public services or read projections rather than arbitrary cross-module mutations. Separate schemas/databases are alternatives, not an initial requirement.

## Proposed contracts and records

Use opaque stable IDs, not display names, for references. Initial observation envelope candidates: `contract_version`, `source_id`, `event_id`, `asset_id`, `run_id`, `attempt_id`, `event_type`, `occurred_at`, and typed payload. Server adds `received_at`, integrity metadata, and durable receipt identity. Field spelling and endpoint paths are not finalized.

Use a uniqueness constraint on tenant/source/event ID. An identical replay returns the original receipt; conflicting reuse is rejected. Distinguish attempts so a successful retry does not erase an earlier failure. Define allowed run transitions and late-event reconciliation explicitly. Invalid input is rejected; accepted-but-unprocessable work remains inspectable. See [API contracts](api-contracts.md) for the proposed acknowledgment, error, ordering and SDK policies.

Proposed record families: assets/lineage, runs/attempts, observations, profile/schema versions, check configurations/results, findings, incidents/finding links, work items, diagnosis reports, and audit events. SQLAlchemy provides persistence mappings; Alembic records schema evolution. PostgreSQL constraints enforce identity and relationships. JSON payloads may preserve validated variable evidence but should not replace all typed columns.

## Database-backed work queue

What: durable work items stored with application data. Why: accepted observations must not disappear when an API process exits. How: persist the observation and its work item in the same database transaction; acknowledge only after commit. A worker claims due work transactionally, uses a bounded lease, computes results, and commits idempotent effects. Expired leases allow recovery after interruption.

Proposed states: pending, leased, succeeded, retryable failure, terminal failure. Track attempts, next-eligible time, lease expiry, and error category. Use bounded backoff and expose exhausted work. Result identity should include observation/check/configuration version. Computation should not hold a long database lock. Acknowledge at-least-once processing; prevent duplicate effects using constraints and transactional completion.

Industry use: this pattern is useful when a single application needs reliable asynchronous work without a separate broker. Alternatives: in-process background tasks (simpler but not durable), Redis/Celery or a broker (richer operations but another service), and workflow engines (more orchestration capability). PostgreSQL polling consumes resources and needs careful leases, retries, and monitoring; revisit it when measured throughput or scheduling needs justify change.

Proposed claim algorithm: select due items with row locks and skip already locked items; atomically record owner, lease token and expiry; commit immediately. Compute outside the claim transaction. Finalization verifies token, current ownership and an unexpired lease before committing results and completion together. An expired worker must not overwrite a replacement worker. Heartbeats renew only the current unexpired lease; processing timeouts and maximum attempts remain bounded. Graceful shutdown stops new claims and either completes current work within a deadline or lets its lease expire. Tenant context is mandatory in every item. Test contention, termination, expired leases, stale completion and terminal failures. Exact SQL/schema and timing values are unimplemented proposals.

## Tenant and database boundaries

Use non-null tenant IDs on tenant-owned records, scoped uniqueness, and composite references preventing cross-tenant relationships. Resolve a `TenantContext` from verified credentials; require it through API services, repositories, worker jobs, evidence reads and future artifact/export/cache keys. A bootstrap workspace is an initial deployment convenience, not authorization. Global platform records need explicit classification rather than arbitrary null tenant IDs.

Synchronous SQLAlchemy/Psycopg is accepted initially: one session per request/work unit, explicit transaction boundaries, no shared concurrent sessions. Blocking database calls belong in synchronous handlers/workers, not directly on an async event loop. Dependency injection supplies settings, sessions, credential context and services without embedding HTTP concerns into domain logic. Interfaces should follow real boundaries; avoid a generic repository framework for every table.

Proposed pool limits are size 3 and overflow 2 per process, with bounded waits and database/statement timeouts. Total connection budget must include all API/worker processes, migration and administrative use. Keep migration credentials separate from the runtime role. Review Alembic scripts and apply once per deployment; do not migrate independently from every API startup. Schema upgrades use backward-compatible expand/contract steps when mixed versions run. See [operations](operations.md).

## Evidence and storage lifecycle

PostgreSQL owns metadata, profiles, check configuration/results and artifact references. Large raw data/model artifacts remain outside the API/database by default. Future S3-compatible storage uses tenant-scoped keys, content metadata and authorized access; Parquet/DuckDB/pgvector require separate use cases. Track evidence hashes and method/configuration versions so investigations remain reproducible.

Retention is policy-driven: propose 30 days for ordinary metadata, subject to review; active incidents may require holds. Audit and backups need independent retention rules. Deletion must be tenant-scoped, bounded, auditable, retryable and aware of evidence dependencies. Mark missing/expired evidence explicitly, and define restoration/re-deletion behavior. No retention or object store implementation exists.

## Time, lineage, and correlation

Store timestamps in UTC, retaining event and receipt time separately. Freshness requires an expected schedule, timezone, grace period, and last expected successful batch. An event-time watermark or explicit lateness policy will control reconciliation. A worker being delayed must be distinguished from a producer being late.

Start with simple run-linked finding groups. Full declared asset-level lineage, downstream impact and correlation are v0.5: shared run/attempt, upstream/downstream edges, time proximity and signatures. Preserve the rule and evidence for every grouping. Avoid collapsing unrelated concurrent incidents. A proposed root-cause candidate is a hypothesis; lineage and time association do not prove causation.

## Safety, resources, and observability

Initial scope is local-first and single operator. Publish ports on loopback, use a separate local management credential and scoped producer keys, and fail closed without valid context. Container processes may bind internally to all container interfaces while host publications stay loopback. Bound payloads/execution, redact logs, and avoid raw dataset retention by default. No public unauthenticated development service is permitted. Full identity/RBAC and shared-deployment gating are in [security model](security-model.md).

Use scoped Compose project resources when authorized; do not attach unrelated volumes/networks. Airflow remains in an optional isolated environment. MLflow is optional for the external demonstration, with separate metadata ownership; sharing a database server would still require distinct databases/roles. Do not provision these now.

Operational signals should include ingestion failures, queue age, lease recovery, check duration/errors, incident volume, and AI request outcomes. A health endpoint alone is insufficient: distinguish process liveness from dependency readiness. Instrumentation and resource limits are planned, not measured.

See [environment assessment](development-environment.md), [acceptance criteria](product-requirements.md), [ML design](ml-design.md), [testing strategy](testing-strategy.md), and [dependency policy](dependency-policy.md). No architecture diagram or accepted ADR is proof that these controls are implemented.

## Proposed organization-based SaaS boundary

See [database design](database-design.md) and [ADR 0008](adr/0008-organization-saas-model.md). One organization is the tenant; `organization_id` is canonical ownership. A workspace belongs to exactly one organization. Use a shared PostgreSQL database and shared `app` schema, scoped uniqueness and composite ownership references. Global users and verified issuer/subject identities are explicitly separate from tenant-owned records.

Owners/admins have action-specific organization-management permissions; admins cannot manage owners. Every human, including owners/admins, needs an explicit workspace operator/viewer grant for pipeline and incident access. Revoked memberships override grants. Producer credentials are separate machine principals in one organization/workspace with explicit pipeline `observations:write` grants; human management roles do not grant ingestion.

Resolve trusted context from verified identity/credential, then check action and resource ownership. Carry context through services, persistence, work items and evidence/artifact access. Planned transaction-local RLS must protect reads/writes alongside application workspace checks and composite constraints. Organization-only filtering cannot enforce sibling-workspace permissions. Global lookup, worker discovery and maintenance require narrow access paths. Phase 03 provides internal identity and resolver-backed action assessments, but no protected resource routes, scoped ingestion, or RLS policies. A bootstrap workspace is not a bypass.

## Phase 02 infrastructure lifecycle

`create_app()` is a composition root with lazy settings loading at lifespan startup. One engine/session factory belongs to each application process; shutdown disposes the pool. Native `python -m pipesentinel` supplies validated host/port to Uvicorn. Neither imports nor startup create tables or run migrations. Readiness connects on demand in a synchronous route.

`get_session` yields one Session per request and closes it on every exit without committing. Services start `with session.begin():` before their first query/write: normal completion commits; exceptions roll back. Do not nest a second begin after autobegin, share Sessions concurrently, or infer tenant authorization from a request-scoped session. A future RLS design must set trusted transaction-local context inside each tenant transaction, including worker units; it must not rely on persistent connection state. See the [learning and file guide](phase02-review.md).
