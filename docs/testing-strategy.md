# Testing, evaluation and quality strategy

Status: proposed domain/security strategy and targets. Health/configuration tests exist and earlier results are recorded in [development environment](development-environment.md), not rerun in Phase 02.11. No tenant-isolation, load or recovery verification is claimed. Reconciled 2026-12-21.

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
