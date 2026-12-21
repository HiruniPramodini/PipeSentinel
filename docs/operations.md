# Operations and deployment requirements

Status: planned operations requirements. Local Compose/bootstrap files exist and earlier connectivity results are recorded, not rerun here. Backups, restores and load tests remain unverified. Reconciled 2026-12-21; operational changes require separate authorization.

## Deployment boundaries

Start with local API, worker and PostgreSQL; API/worker share a release image but own their process lifecycle. Airflow and MLflow remain isolated optional demonstration services. Final self-hosted deployment requires documented identity, TLS, secret injection, backup, upgrades and resource management. Hosted SaaS is a potential model with additional tenant/fairness and operator responsibilities, not a supported offering now. Azure/Terraform remain future candidates, not current dependencies.

Project-scoped names: propose `pipesentinel-dev` and separate `pipesentinel-test`. Do not attach existing volumes/networks or use global cleanup. No fixed global container names, privileged mode or Docker socket mounts. Never change another project's containers, images, networks or volumes. Do not bypass inaccessible executables or permissions.

Canonical defaults: API settings `127.0.0.1:8100` (not wired into the health entrypoint); Compose database `127.0.0.1:55432` maps to container `5432`. Frontend `127.0.0.1:5173` and isolated test database `127.0.0.1:55433` remain proposed. Listener availability is unverified. Port 8000 is not the project API default. Prefer no published database port for container-only clients; use service DNS internally. Container application binding and host publication are separate settings.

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
