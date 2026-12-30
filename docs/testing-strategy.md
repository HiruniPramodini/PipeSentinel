# Testing, evaluation and quality strategy

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.

**Owner-approved 03.04 design, 2026-12-28:** [P1–P8](phase03-04-authorization-matrix.md) are accepted. Earlier owner/admin “manage non-owner members” wording is superseded: only owners may assign/remove administrator roles or mutate an existing administrator membership; admins manage current ordinary members only. Implementation is authorized for assessment and trusted resolution only, without new writers, directory output, routes, migrations or grants. Phase 03.04.1–03.04.7 are formally owner accepted within the assessment-only scope on 2026-12-28.

**Formal scoped acceptance, 2026-12-27:** the owner accepted [Phase 03.03](phase03-03-acceptance-review.md) based on preserved-cluster/volume recovery from 55432 to 15432, the reviewed test-only receipt/function migration and grants, 78 PostgreSQL passes and 353 full-suite passes with zero skips and passing static checks. This did not accept all Phase 03, production authentication/authorization or tenant isolation. At that checkpoint, the 03.04 matrix was still pending; it was later approved and scoped accepted on 2026-12-28 as recorded above. Historical evidence below retains its original scope/counts.

Status: Phase 03.02, 03.03, 03.04 and 03.05 have focused local tests within their implemented scopes. Current access-token tests use RFC 9068-shaped deterministic tokens and a loopback fake issuer; they do not verify a live provider, multi-process JWKS coordination, or deployment/proxy logs. Workspace PostgreSQL tests remain behind their exact-target and privilege gates. RLS, tenant isolation, load and recovery targets remain unverified. See [development status](development-status.md).

## Layers and responsibilities

| Layer | Purpose and initial cases | Candidate tools |
|---|---|---|
| Smoke | Imports, validated settings, app construction, health/readiness behavior | Pytest |
| Unit | Run-state/freshness policy, duration, idempotency conflicts, scope and tenant requirements | Pytest; Hypothesis later for useful state/property tests |
| Contract | Versioned payloads, errors, OpenAPI, SDK retry behavior and compatibility | Pytest, HTTPX |
| PostgreSQL integration | Constraints, rollback, atomic observation/enqueue, concurrency, leases, migration and tenant behavior | Real PostgreSQL with Pytest; dedicated Compose environment first, Testcontainers if justified |
| End to end | Producer to finding to operator action; later identity, investigation and notifications | HTTPX initially, Playwright when frontend journeys exist |
| Security | Negative authorization, tenant/object/link access, revocation, redaction, injection and abuse | Focused tests plus reviewed scanners |
| Performance/recovery | Latency, saturation, restart, stale completion, backup restoration | k6 later; controlled fault scenarios |

Unit tests isolate domain decisions. Integration tests verify real infrastructure behavior. Neither substitutes for the other. SQLite is not a PostgreSQL locking/RLS substitute. Avoid tests that merely repeat implementation; test requirements and failure behavior.

## Compatibility gate

For Python 3.13 and fallback 3.12, record exact interpreter/tool/package versions, OS/architecture, declared support, wheel tags, resolver result, installation/import results, database migration results and behavior checks. Mark unrun cells unverified. Windows success does not establish Linux-container success. Wheel presence and solver success are necessary evidence, not proof of application correctness. See [dependency policy](dependency-policy.md).

## Quality and security gates

Proposed v0.1 CI checks: locked dependency freshness, Ruff lint/format, mypy on typed application boundaries, focused unit/contract tests, PostgreSQL integration and reviewed migration checks. Coverage.py may identify untested branches; no arbitrary total percentage replaces the critical-case checklist. Add browser, dependency/image scanning and benchmark jobs as relevant code/deployment artifacts exist.

Pin CI tools/actions to reviewed versions or immutable references and grant least privilege. Trivy, Dependabot or alternatives are candidates, not configured services. A passing scanner is not a proof of security. No unresolved critical/high findings without a documented reviewed exception, owner and expiry. Secrets scanning must include untracked files during local review and tracked history when release review is authorized.

## Proposed benchmark workloads

No figures below have been achieved. Execute only in authorized isolated resources, never by disturbing existing workloads. Fix test duration, random seed, payload distribution, arrival pattern, warm-up and concurrency before collection. Report repetitions, hardware/resource limits, OS/image/package versions, database size/indexes, failures, p50/p95/p99, memory, CPU and queue age. Keep client and server clocks/measurement boundaries explicit.

| Workload | Proposed target |
|---|---|
| Ingestion: 25 requests/s for 10 minutes, 1 KiB events, 10% identical retries, one active producer | >=99.5% of valid requests receive durable receipts; p95 request-to-durable-receipt <=500 ms, zero loss of acknowledged logical events, zero duplicate effects; report all errors/rejections, timeouts and achieved throughput |
| Overload: 100 requests/s for 60 seconds | Bounded memory and queue growth under configured limits; explicit backpressure/rejection rather than false acknowledgment or silent loss |
| Queue recovery | Kill only the authorized project test worker during a claim; work becomes eligible after its configured lease and is reclaimed within two poll intervals under the declared idle test conditions; stale completion is rejected |
| ML batch: 100,000 rows, 20 monitored columns, one active demo pipeline | A12 p95 durable-observation-to-finding <=60 seconds; separately report profiling, upstream batch wait and full end-to-end delay |
| Backup restore, v0.9 | Candidate RPO <=24 hours and RTO <=60 minutes on the declared dataset; record restore validation and security/retention reconciliation |

RPO is the maximum tolerable data-loss interval; RTO is the target restoration time. These proposed operational objectives are not current service guarantees. Throughput figures do not establish multi-tenant scale. Before shared deployment, add fair-share/multi-tenant noisy-neighbor workloads and agree a capacity envelope.

## Failure and security scenario checklist

- Lose response after commit; retry identical event; concurrently submit conflicting IDs.
- Interrupt API/worker at transaction boundaries; recover lease; reject stale owner; exhaust attempts.
- Reorder start/terminal events, introduce retry attempts, missing completion and inconsistent clocks.
- Use missing/wrong tenant context, valid key on unauthorized asset, revoked credential, and cross-tenant foreign references.
- Reuse pooled connections across contexts; test worker, artifact, export, report, lineage and AI retrieval boundaries.
- Exceed payload/rate/queue limits; redact credentials in logs and error responses.
- Exercise malicious evidence and provider outage without granting AI additional tools.
- Restore an isolated backup, compare counts/invariants, and reconcile revoked keys/deleted records before exposure.

## ML and AI research evaluation

Follow [ML design](ml-design.md): compare fixed thresholds, Z-score, IQR, MAD, Isolation Forest and LOF under the same chronological splits, features and tuning budget. Publish precision/recall/F1/false-positive rate and detection latency, including misses, uncertainty and failure modes. Use versioned datasets, frozen held-out scenarios, baseline forecasting and no future-information leakage. Statistical drift reports effect size, sample size and assumptions; repeated tests need explicit false-alert assessment.

AI evaluation covers root-cause ranking, evidence grounding, unsupported claims, abstention, recommendation usefulness, cost and latency with human review. Deterministic statistics stay outside the LLM. No synthetic score establishes real-world reliability.

## Independent implementation workflow

**LEARN FIRST:** understand what each layer can prove and what it cannot. **DO IT YOURSELF:** after authorization, write the failure checklist and one meaningful test before implementing its behavior; wait for review. **GUIDED SUPPORT:** ask for a focused hint before a complete solution. **REVIEW AND VERIFY:** record exact commands/outcomes, including failures and unrun checks. **INTERVIEW READY:** explain why test doubles cannot validate database locks or tenant RLS.

SaaS acceptance must also cover ordinary members without workspace grants, viewer mutation denial, admin owner-management denial, concurrent last-owner changes, scoped producer grants/expiry/revocation, mismatched composite ownership, sensitive-table grants, narrow lookup/worker discovery and RLS context leakage across commit/rollback/errors/reused connections. See [database verification gates](database-design.md). These tests are missing, not passed.

## Workspace authorization verification gates

Before accepting an assessment-only workspace authorization implementation,
verify the owner-approved 16-action/144-combination policy in the
[security model](security-model.md#owner-approved-workspace-action-policy--2026-12-30).
For each action, test Owner/Admin/Member with no grant, Viewer, and Operator;
organization role must not change outcomes for an identical grant.

Positive and negative cases must include: each supported read with exact active
evidence; owner/admin/member without a grant; Viewer on `pipeline.create`;
Operator on deferred actions; self-grant; access through another user's grant;
cross-organization and sibling-workspace selectors; inactive account,
organization, membership, workspace, pipeline; revoked grant; unknown/ambiguous
evidence; and unknown/future action names. Assert that list results are filtered
by exact trusted organization/workspace and active state before returning data.
Assert that only the approved workspace/pipeline projections and list limits are
returned.

Every ALLOW is assessment-only. Verify no assessment writes and no reusable
authorization token is produced. Any future mutation requires fresh in-transaction
evidence evaluation and is outside this implementation gate.

The approved runtime column scope is in the
[database design](database-design.md#workspace-authorization-runtime-select-scope).
Unit/security cases remain independent of a database; PostgreSQL integration
requires its own successful isolated-target safety preflight. This documentation
does not authorize applying the SELECT grants. Keep migrations, routes, writer
behavior, grant administration, RLS, and production deployment outside this gate.

## Phase 02 executed evidence

Phase 02 completion was accepted by the owner after reproducing the full suite and all 26 PostgreSQL cases against `pipesentinel_test`. The development database was not targeted by that reproduction.

Final full suite: **109 passed, no skips, one existing Starlette/HTTPX deprecation warning**. All **26 PostgreSQL cases** ran against `pipesentinel_test`; no SQLite substitution was used. They cover actual migration/schema comparison (including Alembic check), commit/rollback/cleanup, ownership and scope constraints, representative CHECK/unique failures, verifier access, restricted runtime privileges and empty-table roundtrip. Earlier 26-skip checkpoints are historical, not the current result.

Unit/offline tests isolate both runtime and migration settings and verify alias conflicts/source precedence, lifecycle, dependencies, readiness success/failure, redaction, target rejection and frozen SQL. Regression tests prevent the canonical-versus-stale migration-key discrepancy. Integration fixtures override both migration aliases and restore them after the run.

The runner privately supplies the explicit three test variables from [operations](operations.md). It cannot select normal development; it requires matching local targets/roles, no query overrides and exact consent. Existing rows/unexpected tables stop testing. Downgrade locks domain tables and refuses any rows before dropping empty test tables; it never removes a database or touches development. In-process API readiness was checked separately against the migrated development runtime role.

Ruff/mypy/offline compatibility/lock checks passed as recorded in the historical [Phase 02 report](phase02-review.md). No test count establishes exhaustive concurrency, security, load or recovery verification. Phase 03 tests exist for implemented token, identity, organization and workspace assessment behavior; live-provider, gated PostgreSQL workspace, RLS, deployment-log and production-isolation verification remain incomplete.

## Phase 03.02 authentication test gates

Phase 03.02 tests cover RFC 9068 access-token typing and required claims, signature/issuer/audience/time checks, subject shape, exact discovery issuer, bounded JWKS bytes and key count, duplicate signing-key IDs, rotation, failed-fetch cooldown, cross-provider refresh sharing, outage and sanitized API failures. Eight concurrent unknown-key lookups produce one refresh in the loopback fake-provider test. This is per-process behavior, not distributed coordination. Tests do not verify a live provider, whether its subject is human, or proxy/server/tracing log redaction. Authentication success proves token identity claims only, not organization/workspace authorization. RLS remains unimplemented.

Combined post-implementation regression: **140 passed, zero skipped, one existing Starlette/HTTPX deprecation warning**, including all 26 PostgreSQL cases against `pipesentinel_test`. Development was not targeted by this run. The warning remains technical debt; no dependency change was made for it.
