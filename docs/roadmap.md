# Roadmap and release gates

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.

**Owner-approved 03.04 design, 2026-12-28:** [P1–P8](phase03-04-authorization-matrix.md) are accepted. Earlier owner/admin “manage non-owner members” wording is superseded: only owners may assign/remove administrator roles or mutate an existing administrator membership; admins manage current ordinary members only. Implementation is authorized for assessment and trusted resolution only, without new writers, directory output, routes, migrations or grants. Phase 03.04.1–03.04.7 are formally owner accepted within the assessment-only scope on 2026-12-28; Phase 03.05 implementation remains gated.

**Formal scoped acceptance, 2026-12-27:** the owner accepted [Phase 03.03](phase03-03-acceptance-review.md) based on preserved-cluster/volume recovery from 55432 to 15432, the reviewed test-only receipt/function migration and grants, 78 PostgreSQL passes and 353 full-suite passes with zero skips and passing static checks. This does not accept all Phase 03, production authentication/authorization or tenant isolation. Residual security and lifecycle gates remain; the [03.04 matrix](phase03-04-authorization-matrix.md) is owner approved and its implementation is verified and formally owner accepted within the assessment-only scope. Historical evidence below retains its original scope/counts.

**Owner-confirmed scope checkpoint, 2026-12-27:** every human requires explicit
workspace grants. Lifecycle HTTP adapters belong to future 03.08 protected management
routes. Successful identity linking and global status-management workflows belong to
separately authorized v0.7 lifecycle work, with proof/authority/audit/owner-continuity
gates retained. Current 03.03 inactive-state enforcement and provisioning verification
remain required. [Host-port recovery](postgres-host-port-migration.md) was explicitly approved and executed with the existing volume/cluster preserved; no additional infrastructure operation is implied.

**2026-12-27 review gate:** [Activation preparation review](phase03-03-activation-preparation-review.md) records the historical preparation authorization and then-unresolved policy/scope questions, now resolved by the owner. Earlier broad owner/admin access wording is not an implemented bypass or a new policy decision. That preparation history does not authorize additional execution or later phases.

Status: planned, reviewed 2026-12-09. No release is implemented. Estimates assume roughly 8-12 focused hours per week from one undergraduate and will change with learning needs and environment findings. Dates are not promises.

## Foundation and early delivery

Phase 01A established the fourteen original foundation files. Phase 01B performed read-only assessment. Historical Phase 02.11 authorized documentation reconciliation only. Phase 02 foundation and database execution are locally verified and owner accepted. Phase 03.01 architecture direction and Phase 03.02 bearer-token authentication are owner accepted with documented token-type and deployment-log-redaction gates. Phase 03.03 is now owner accepted within its reviewed internal-service/local-verification scope; 03.04 assessment-only implementation is verified and formally owner accepted within the assessment-only scope; 03.05 and later implementation remain unauthorized.

The original environment inventory plan is historical; current files and recorded checkpoint results are summarized in [development status](development-status.md). The historical compatibility direction was: Python 3.13 leads, 3.12 is fallback, uv is preferred, and PostgreSQL 18 is a candidate. Do not reinstall Python/Docker or bypass permissions. Preserve existing Docker resources. Runtime ADR acceptance requires actual verification and a recorded decision. Every significant practical task follows the independent learning policy in [AGENTS.md](../AGENTS.md); the owner attempts implementation before complete solutions are supplied.

**Provisional v0.1 target: approximately one to two weeks of authorized practical work.** This is an aggressive target, not a guaranteed deadline. It depends on access, owner learning time and a narrow scope without Airflow, ML training, experiments or a broad UI. Re-estimate after environment verification; do not skip correctness or independent learning to meet it.

| Step toward v0.1 | Deliverable | Exit evidence |
|---|---|---|
| Owner-led compatibility | Runtime/dependency comparison and scoped environment plan | Verified tool access, candidate matrix, approved isolated results |
| Persistence and ingestion | Tenant/asset/run identity, credentials, migrations, versioned validation and deduplication | Contract, negative authorization and database checks |
| Durable checks | Worker leases/retries, execution and freshness rules | Restart/replay/late-event fixtures |
| Operator slice | Minimal run/incident view and acknowledgment/resolution workflow | A01-A04, A11, A15, A17-A18 demonstrated; focused CI and onboarding |

A synthetic producer script or test fixture can demonstrate v0.1 without Airflow. The future Python SDK should initially wrap only stable ingestion operations. Packaging and rich convenience APIs should not delay the working slice.

## Incremental releases

| Release | Additional work | Gate | Additional effort estimate |
|---|---|---|---|
| v0.1 Pipeline Monitoring | Tenant-aware registration, scoped ingestion, retries/duration/freshness, durable queue, minimal incident workflow | A01-A04, A11, A15, A17-A18 | Provisional 1-2 weeks if feasible |
| v0.2 Data Reliability | Pandas/Pandera adapter, profiles, schema policies, quality checks, data failure fixtures | A05 plus earlier gates | 2-3 weeks |
| v0.3 ML Intelligence | Six anomaly methods, statistical data/feature drift, held-out comparison | A06-A07 plus earlier gates | Re-estimate after v0.2 |
| v0.4 Model Observability | Model versions, forecast backtests, prediction drift, delayed actuals, performance, MLflow links | A09-A12 plus earlier gates | Re-estimate after v0.3 |
| v0.5 Lineage and Agentic Investigation | Lineage/impact/correlation, bounded evidence tools, optional Gemini, evaluation | A08, A13-A15 plus earlier gates | Re-estimate after v0.4 |
| v0.6 Frontend Workflows | Complete responsive operator interface and accessible investigation journeys | A19 plus earlier gates | Break down after core workflows stabilize |
| v0.7 Organizations and Identity | Teams, OIDC, memberships, RBAC, complete tenant-isolation enforcement | A20 plus applicable security gates | Identity-provider decision first |
| v0.8 Integrations | Email/Slack/webhooks, subscriptions, historical reports, SDK/integration guides | A21 plus earlier gates | Connector/delivery contracts first |
| v0.9 Production Hardening | Security/load/recovery, retention, audit review, deployment/runbooks | A22-A23 plus earlier gates | Measured workload and threat review first |
| v1.0 Public Release | Fully functional within documented limits; cumulative evidence and licensing | A16 and all cumulative gates | Release review determines readiness |
| v2.0 Proposed Direction | Justified streaming/scaling and approved automated remediation | New policy, safety and workload gates required | Unscheduled |

Acceptance IDs are defined in [product requirements](product-requirements.md); benchmark definitions are in [testing strategy](testing-strategy.md). The earlier 12-18-week overall estimate is superseded by the expanded scope. No defensible total completion estimate exists yet. Break down each release with owner learning time, security work and contingency before scheduling. Early working releases support internship applications without claiming production readiness.

## Engineering and research sequencing

1. Persist trustworthy evidence before adding detection sophistication.
2. Build deterministic checks and a small reproducible failure suite.
3. Freeze experimental protocols, compare fixed threshold, Z-score, IQR, MAD, Isolation Forest, and LOF candidate; select using measurements.
4. Add drift, then model outcomes and delayed-label handling.
5. Evaluate lineage/correlation independently, then evaluate AI against a deterministic summary with provider failure and untrusted-evidence cases.
6. Complete frontend, organization/authorization and integration workflows before shared deployment.
7. Measure recovery, security, performance and retention behavior before a public release claim.

Airflow integration is optional demonstration work after the producer contract works, tentatively v0.2-v0.4 depending on resources. It is not a v0.1 dependency. CI is planned from v0.1; no workflow is present at this review. Authentication/tenant boundaries start in v0.1 even though complete organization workflows are v0.7.

## Risks and scope controls

| Risk | Response |
|---|---|
| Limited Docker memory and other workloads | Measure available capacity; run minimal core; keep Airflow/MLflow optional; never stop unrelated containers |
| Runtime/dependency incompatibility | Separate environments and select supported exact versions from evidence |
| Excessive UI or orchestration scope | Ship one narrow end-to-end operator workflow first |
| Synthetic benchmark overfitting | Hold out scenario families/combinations and publish limitations |
| Poor detector scores | Analyze failure modes and revisit assumptions; do not fabricate or hide results |
| External AI cost/availability | Optional provider, bounded calls, deterministic fallback |
| Undergraduate learning time | Explain decisions and revise estimates without bypassing fundamentals |

## Beyond v1.0

v2.0 proposes streaming, measured scaling and carefully scoped automated remediation governed by explicit human-approved policies. Approval must identify the action, scope, conditions, expiry and revocation path; require audit, rollback and safety evaluation. It is not current authorization. Microservices, Kafka, Redis, Celery and Kubernetes require measured justification. Seasonal/multivariate research and additional standards adapters remain separately prioritized possibilities.

## Phase 02.11 and next authorization gate

**Verified observations:** backend health/settings/tests, manifest/lock and local PostgreSQL infrastructure files exist. Earlier recorded results are retained as historical evidence; the owner has now reproduced the 109-test baseline and 26 PostgreSQL cases. At that historical checkpoint [ADR 0008](adr/0008-organization-saas-model.md) was proposed. Its nine-table persistence and Phase 03.01 architecture direction are now owner-accepted; enforcement remains future implementation work.

v0.7 denotes complete organization UX/lifecycle workflows, not deferral of foundational authorization. RLS/isolation and operational gates precede any shared deployment regardless of version. The earlier 1-2 week v0.1 estimate is historical and needs re-estimation for this security scope.

**DO IT YOURSELF:** after explicit implementation authorization, submit the action matrix and negative-test plan before persistence/security implementation. Acceptance: cover all roles/actions, sibling workspaces, cross-organization links, absent context, revocation, owner concurrency and pooled transaction reuse. Wait for review. No implementation is authorized by this documentation phase.

## Phase 02 completion review

The owner-approved foundation is implemented and locally verified: canonical/legacy settings, synchronous engine/session/lifespan/readiness, nine typed ORM models, reviewed migrations and restricted current table permissions. The approved `pipesentinel_test` setup and all 26 real PostgreSQL cases passed, including the empty-table roundtrip. Only then was development upgraded to `0001_foundation`; final schema/readiness verification passed. The final complete suite reports **109 passed, zero skipped**, plus one existing dependency warning. [Development status](development-status.md) and [complete review](phase02-review.md) contain actual evidence.

The earlier authentication blocker was a canonical-versus-legacy migration-key discrepancy. No password resets, .env edits or permission weakening were used. A post-upgrade reflection check also required setting the migration connection search path before dialect initialization; the corrected check passes without new DDL.

Phase 02 verification is complete within its local scope and owner accepted: the full suite has 109 passes, zero skips, including all 26 PostgreSQL cases against the isolated test database; the development database was not targeted in that reproduction. One existing deprecation warning remains. This is not v0.1 shipment, production readiness or tenant isolation. Phase 03.01 decisions are accepted architecture, not implemented controls. Existing development future-table default grants remain an explicitly gated issue; no change was made.

## Phase 03 staged authorization

03.01 — architecture direction accepted. 03.02 — bearer access-token verification and FastAPI identity dependency implemented and tested; OIDC provider deployment, authorization-code/session flow and identity lifecycle remain outside this slice. 03.03 — owner-accepted internal identity/account/organization provisioning and isolated verification; HTTP adapters/linking/status workflows retain their explicit deferrals. Later stages cover organization/workspace authorization, machine authentication, database isolation/RLS, protected management APIs, audit and final review. Introduce negative security tests in each stage. No shared/public tenant API is production-ready before its authorization and isolation gates pass.
