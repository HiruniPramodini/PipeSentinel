# Operations and deployment requirements

**Formal scoped acceptance, 2026-12-27:** the owner accepted [Phase 03.03](phase03-03-acceptance-review.md) based on preserved-cluster/volume recovery from 55432 to 15432, the reviewed test-only receipt/function migration and grants, 78 PostgreSQL passes and 353 full-suite passes with zero skips and passing static checks. This does not accept all Phase 03, production authentication/authorization or tenant isolation. Residual security and lifecycle gates remain; the [03.04 owner-led matrix exercise](phase03-04-organization-action-policy-plan.md) must be approved before implementation. Historical evidence below retains its original scope/counts.

Status: Phase 02 local setup/migration/schema/privilege and in-process readiness checks executed successfully. Broader operational requirements remain planned: no backup/restore, production or load-test claim. See [Phase 02 report](phase02-review.md).

## Deployment boundaries

Start with local API, worker and PostgreSQL; API/worker share a release image but own their process lifecycle. Airflow and MLflow remain isolated optional demonstration services. Final self-hosted deployment requires documented identity, TLS, secret injection, backup, upgrades and resource management. Hosted SaaS is a potential model with additional tenant/fairness and operator responsibilities, not a supported offering now. Azure/Terraform remain future candidates, not current dependencies.

Project-scoped names: propose `pipesentinel-dev` and separate `pipesentinel-test`. Do not attach existing volumes/networks or use global cleanup. No fixed global container names, privileged mode or Docker socket mounts. Never change another project's containers, images, networks or volumes. Do not bypass inaccessible executables or permissions.

Canonical defaults: API settings `127.0.0.1:8100` (not wired into the health entrypoint); verified local Compose database endpoint `127.0.0.1:15432` maps to container `5432` (owner-approved recovery verified; see [controlled port migration](postgres-host-port-migration.md)). Frontend `127.0.0.1:5173` remains proposed. The existing isolated `pipesentinel_test` database uses the same PostgreSQL server and prepared host endpoint; no second instance is proposed here. Publication and Windows loopback connectivity on 15432 are now verified. Port 8000 is not the project API default. Prefer no published database port for container-only clients; use service DNS internally. Container application binding and host publication are separate settings.

Proposed memory budgets: PostgreSQL 768 MiB, API 384 MiB, worker 384 MiB, optional frontend 512 MiB. These are hypotheses, not measured minimums. The owner reports about 7.61 GiB Docker allocation; available headroom is unknown. Measure CPU, memory, disk and existing usage read-only before provisioning. Keep build/test headroom and profile heavy experiments separately.

## Database and work processing

Use a reviewed patched PostgreSQL 18 image candidate and immutable image references after validation, not an unreviewed `latest` tag. Volume paths vary by major image version; verify selected-version documentation. Separate non-owner runtime and migration credentials; set bounded connection/statement/lock waits and monitor connection budgets. Initial SQLAlchemy pool proposal: size 3, overflow 2 per process; do not add another pool without need.

Review migrations, back up before risky changes, and apply once using a controlled migration step. Prefer expand/contract changes for mixed-version compatibility. A downgrade is not guaranteed data recovery. Test empty-database and previous-version upgrades plus rollback/recovery plans. Do not use ORM `create_all` as deployment migration management.

Work items have bounded retries, attempt counts, lease owner/token/expiry and terminal error visibility. Monitor queue age, depth and exhausted jobs. Graceful shutdown stops new claims; in-flight work either finalizes within a deadline or expires safely. Replaying failed work is authorized, scoped and idempotent; do not silently delete failures or regenerate event IDs to evade conflicts.

## Platform observability and limits

Use structured logs with request, tenant, run, observation and work IDs where authorized and safe. Never log authorization headers, raw keys, full database URLs or unrestricted payloads. Keep tenant IDs out of unbounded public metric labels. Separate liveness from dependency readiness; report check errors and unavailable AI honestly.

Proposed operational metrics: durable ingestion failures/latency, rejection rate, queue depth/oldest age, claim recovery, check duration/errors, database pool waits, incident counts, notification delivery and AI cost/latency. Prometheus/Grafana/OpenTelemetry are candidates as needed; none is implemented. Trigger operator-visible warnings for retry exhaustion and growing backlog; exact alert thresholds require measurements.

Bound body size, request duration, concurrency, queue depth, query pagination, job time and artifact size. Apply per-key/tenant and global quotas before shared deployment; per-process rate limits do not produce a global limit across replicas. Reject overload explicitly without acknowledging uncommitted work. See [benchmark targets](testing-strategy.md).

## Backup, restoration and retention

Propose ordinary metadata retention of 30 days; audit duration, investigation holds, artifact lifetime and backup expiry are unresolved. Align deduplication retention with the supported retry horizon in [API contracts](api-contracts.md). Deletion jobs must be scoped, bounded and retryable, with evidence-dependency checks and explicit tombstones where necessary. Never silently present deleted evidence as available.

Before v0.9, define encrypted backup destination, schedule, access, integrity checks and lifecycle. A database dump is a starting alternative; physical backup/PITR may be justified by tighter RPO. Large artifacts need coordinated backup/reference consistency. Candidate objectives: RPO <=24 hours, RTO <=60 minutes on the declared workload, subject to a real restore rehearsal.

Restore only to isolated project resources first. Verify schema version, record counts, relationships, queue state and artifact integrity. Reconcile expired/deleted data and revoked credentials before enabling access: restoration must not silently reactivate compromised keys or reintroduce deleted data. Document who approves cutover and how evidence of recovery is preserved. Having a backup file is not proof of recoverability.

## Future runbooks and release evidence

Write concrete reviewed procedures as implementation exists for database unavailable, backlog/retry exhaustion, malformed producer events, credential compromise, provider outage, notification failure, failed migration and restoration. Each needs symptoms, safe read-only diagnosis, scoped authorized action, verification, rollback and escalation. Do not invent runnable commands for absent services.

v1.0 requires a changelog, supported configuration/workload envelope, versioned API/SDK guides, installation/upgrade instructions, measured tests/security findings, restore evidence and known limitations. Local startup alone does not establish production readiness. Licensing, third-party notices and release signing/provenance policy remain release-review decisions.

## Owner learning

**LEARN FIRST:** images, containers, persistent volumes, transactions, leases, RPO and RTO. **DO IT YOURSELF:** when authorized, propose a scoped resource inventory and recovery checklist before writing Compose or starting services. **INTERVIEW READY:** explain why recreating a container may preserve or lose data, and why restoring a database can create a credential-security incident.

## Phase 02 verified operations and boundary

The approved scoped setup created `pipesentinel_test` and initialized only that database's schema/grants/defaults. All isolated PostgreSQL cases and the complete suite passed before development was upgraded non-destructively. Both databases are now at `0001_foundation`, with empty domain tables and restricted current table privileges. No development downgrade, database deletion, volume removal or cluster-wide role/credential change occurred. Do not rerun the creation script against the existing test database. See [execution scope](phase02-database-approval.md) and [actual report](phase02-review.md).

Canonical database variables are `PIPESENTINEL_DATABASE_URL` and `PIPESENTINEL_MIGRATION_DATABASE_URL`; `DATABASE_URL` and `MIGRATION_DATABASE_URL` remain legacy aliases. Within a source canonical wins; initialization arguments override environment, then dotenv, then defaults. Alembic and the test runner use the shared migration loader. An old bare migration value caused previous diagnostic failures. The real owner .env was preserved.

The reusable engine has pool size 3, overflow 2, pool wait timeout 5 seconds, connect timeout 3 seconds, pre-ping and statement timeout 3000 ms. SQL echo is disabled and parameters hidden. These bound individual operations, not a guaranteed end-to-end readiness deadline or measured capacity. Migration connections use NullPool, early search_path=public, connect timeout 3 seconds, statement timeout 10000 ms and lock timeout 3000 ms. Setting search_path only after SQLAlchemy connects can leave its cached default schema stale; the initial post-upgrade comparison exposed and corrected this. No global/role search path was altered.

Alembic requires the expected local database/migration role, actual identity/schema ownership and expected table inventory. `app.alembic_version` records schema history. Startup does not create tables or migrate. The applied upgrade revokes PUBLIC/runtime access only on its newly created tables/version table. Old development default grants remain unchanged and require separate scoped approval; future migrations must review effective grants before domain access is enabled.

The test runner privately sets exactly `PIPESENTINEL_TEST_MIGRATION_DATABASE_URL`, `PIPESENTINEL_TEST_DATABASE_URL` and `PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES=pipesentinel_test` in its child environment. It derives URLs in memory without changing dotenv. Tests reject ordinary development targets, URL query overrides, mismatched endpoints/roles and missing exact consent; actual identities/flags are checked before DDL. Fixtures refuse unexpected tables/rows. Downgrade locks all domain tables and refuses nonempty tables before dropping only empty disposable tables. There is no automated database deletion.

From backend, rerun the reviewed isolated suite with `.venv/Scripts/python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -m integration -v --tb=short -p no:cacheprovider`. The same runner without the marker selection executes all tests. Do not manually point it at development. Current development revision/schema can be inspected using `uv run --offline --no-sync alembic current` and `uv run --offline --no-sync alembic check`. No new migration execution is implied by these read-only checks.

No network API server was started. The in-process real-database health/readiness checks passed. A future authorized source-layout launch from backend is `uv run --offline --no-sync uvicorn pipesentinel.api.main:app --app-dir src --host 127.0.0.1 --port 8100`. The optional native module runner requires PYTHONPATH/src or an installed package; no editable installation was performed. Direct Uvicorn host/port flags are explicit rather than automatic settings consumption.

Stop at Phase 02 owner review. Shared/public deployment remains blocked on Phase 03 authorization/RLS plus operational recovery/abuse gates, not on migration success alone.
