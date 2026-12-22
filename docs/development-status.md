# Development status

Current boundary: **Phase 02 — owner accepted and locally verified. Phase 03.01 architecture accepted. Phase 03.02 bearer-token authentication implemented and locally verified; Phase 03.03+ not authorized.** No product release, production-readiness or tenant-isolation claim is made. This checkpoint supersedes the earlier authentication-blocked status notes.

| Classification | Current evidence |
|---|---|
| Implemented and locally verified | Canonical/legacy settings aliases; pooled synchronous engine and request-scoped sessions; FastAPI lifespan, liveness/readiness; nine typed ORM models; initial Alembic upgrade; restricted current table privileges. |
| Verified database state | `pipesentinel` and isolated `pipesentinel_test` each contain nine domain tables plus `app.alembic_version`, at `0001_foundation`. ORM/schema comparison passes. Both have zero domain rows after verification. |
| Verified tests | **109 passed, zero skipped, one existing Starlette/HTTPX warning** in the final complete suite, including all **26 PostgreSQL integration cases**. Empty-table downgrade/upgrade ran only in `pipesentinel_test`. |
| Verified quality | Ruff lint/format pass (32 Python files); mypy passes (23 source/migration/script files); 38 installed packages compatible; offline lock check succeeds (39 resolved packages); `git diff --check` passes. See [complete review](phase02-review.md). |
| Phase 03.02 verified | PyJWT 2.15.1 and cryptography 51.0.1 locked/installed; 139 full-suite tests passed with 26 PostgreSQL cases and one existing warning; Ruff, format, mypy, lock check and package check pass. |
| Not implemented | OIDC provider deployment/browser login session; identity lifecycle; RBAC/workspace permission enforcement; machine authentication; trusted tenant context and RLS. Relational constraints and token verification do not establish tenant isolation. |
| Future work | Ingestion, durable worker, checks, incidents, SDK, dashboard, AI and hosted operations remain roadmap work. |

## Resolved configuration discrepancy

The owner successfully used `PIPESENTINEL_MIGRATION_DATABASE_URL`; earlier Codex checks used stale `MIGRATION_DATABASE_URL`. Reproducing the owner's exact command with `backend/.venv/Scripts/python.exe` from the repository root succeeded. The shared `MigrationSettings` loader and test runner now use the prefixed key first, with the old name as a compatibility alias. Runtime similarly accepts canonical `PIPESENTINEL_DATABASE_URL` before `DATABASE_URL` within one source. Source precedence remains initialization arguments, environment, dotenv, then defaults. Regression tests cover conflicting aliases and source precedence.

This was a key-selection discrepancy, not a demonstrated CMD/sandbox, Python, server, cached-settings or password failure for the owner's canonical value. Earlier blocked attempts were historical checks of the legacy setting and did not disprove the owner's successful canonical setting. No password reset, `.env` edit or authentication-rule change was performed.

## Actual scope and privileges

The approved setup created only `pipesentinel_test` inside the existing PipeSentinel PostgreSQL container/storage. It initialized that database's schema/grants/defaults without cluster-wide role changes. The isolated suite passed before the non-destructive development upgrade. No development downgrade or existing user-record deletion occurred. No container/volume was removed, recreated or reconfigured.

Both databases remain owned by `pipesentinel_admin`; `app` and its tables are owned by `pipesentinel_migrator`. App/migrator roles have no memberships and no superuser, CREATEDB, CREATEROLE, replication or BYPASSRLS flags. Runtime has schema USAGE but no schema CREATE and no domain/version table privileges; PUBLIC has no table privileges. RLS is absent.

**Remaining gated risk:** old development default privileges still grant runtime SELECT/INSERT/UPDATE on future migrator tables. Existing migrated tables explicitly revoke those grants; test database defaults are empty. No change to old development defaults was authorized/executed. Every later migration must review effective grants until the owner approves scoped default-grant remediation. Full authorization/RLS/audit/recovery gates still precede shared deployment.

## Environment and handoff

API settings default to loopback **8100**; PostgreSQL uses host **55432**, container **5432**. In-process live `/health` and `/ready` return 200; connections are returned and resources cleared on shutdown. No network API server was started. The source package is not installed editable; launch from `backend` with Uvicorn's `--app-dir src`, or explicitly set PYTHONPATH for the native module runner. No dependencies or lock contents changed.

**LEARN FIRST / INTERVIEW READY:** review engine versus Session, transaction ownership, composite FKs versus row authorization, alias/source precedence and the difference between database/schema ownership and runtime grants. [Phase 02 review](phase02-review.md) contains the file guide, actual commands, intermediate failures, remaining risks and interview questions.

**DO IT YOURSELF:** review the diff and completion evidence, explain the test/development boundary and why runtime table access remains closed, then select meaningful commits. Suggested separate commands are in the review; none was executed. Stop here until explicit approval of Phase 03 and its owner-led implementation slice.
