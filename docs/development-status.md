# Development status

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.
**Current Phase 03/04 status:** Phase 03.02 now enforces RFC 9068 access-token typing/claims, subject shape, bounded JWKS response/key count, and a process-wide per-issuer refresh gate. Tests use a loopback fake issuer; live-provider behavior and provider-specific human-grant semantics are not verified. Phase 03.03/03.04 retain their scoped owner acceptance. Phase 03.05.6 assessment code and Phase 03.05.7 local tests are implemented; the separate Phase 03.05.8 PostgreSQL privilege preflight/integration gate remains blocked because explicit test database URLs and test approvals are absent, so no exact database target or current grants were verified. Phase 03.05.9/final owner acceptance is not complete. The final local suite run reports 490 passed, 111 guarded integration skips and one warning. Ruff and formatting pass; source plus focused changed security test mypy passes, while full `src tests` mypy reports 80 errors in 12 test files. No database privilege, schema, route, writer or deferred capability was added. Phase 04 implementation has not started; the first recommended task is the versioned batch telemetry contract described in the [roadmap](roadmap.md#phase-04-readiness-and-first-implementation-task).

**Phase 03.05 owner approval, 2026-12-30:** the independent matrix review concluded ACCEPT WITH AMENDMENTS; the owner accepted the amended 16-action/144-combination policy, workspace and pipeline detail projections, pipeline-list fields and bounds, exact minimum runtime SELECT design, and assessment-only backend implementation/testing (unit, security, and PostgreSQL integration, subject to isolated-target preflight). This records approval stated in the project conversation; no owner identity or signature is asserted. `pipeline.update_metadata` and unsupported capabilities remain deferred. Durable requirements are maintained in the [security model](security-model.md#owner-approved-workspace-action-policy--2026-12-30), [database design](database-design.md#workspace-authorization-runtime-select-scope), [API contracts](api-contracts.md#owner-approved-workspace-read-projections), and [testing strategy](testing-strategy.md#workspace-authorization-verification-gates).

## Historical checkpoint — Phase 03.03 scoped owner acceptance, 2026-12-27

**CODEX ASSISTED — REVIEW AND VERIFY.** Owner-approved recreation recovered
`127.0.0.1:15432 -> 5432` while preserving image, exact existing volume, network,
PGDATA, cluster identifier 7719116644299812907, database/role inventories and credential
settings. Private endpoint edits were owner-performed; `.env` remained unchanged during
execution. Full restricted-role preflight passed before test-only 0002_org_provisioning
and seven reviewed grants. No application SQL targeted development.

**Actual results:** 31 organization PostgreSQL cases passed, then **78 PostgreSQL
cases passed / 275 deselected**, then **353 full-suite passes, zero failures/skips**,
one existing Starlette/HTTPX warning. Ruff/format (58 files), mypy (38 files), uv
compatibility (42 packages) and offline lock (43 packages) pass. A test-only correction
changed the RESTRICT deletion expectation to 23001 and added parent-row preservation
checks; the initial 30-pass/1-failure run is retained in the evidence. Fresh final
metadata/head/owners/function/ACL checks pass; ten domain tables are empty at
0002_org_provisioning with 17 SELECT/14 INSERT/zero UPDATE columns plus one function
EXECUTE. Reviewed migration/grant hashes are unchanged.

Explicit workspace grants for every human and lifecycle deferrals are owner accepted.
The owner formally accepted 03.03 within this reviewed implementation scope on 2026-12-27; entire Phase 03 and production authentication/authorization readiness remain unaccepted. No tenant-isolation claim.
The [acceptance evidence](phase03-03-acceptance-review.md) and [owner-led 03.04 plan](phase03-04-organization-action-policy-plan.md) record the historical accepted scope and matrix-design exercise. The 2026-12-30 workspace matrix approval is recorded in the maintained security/API/database documents.
At that checkpoint, no 03.04 implementation, commit or push had occurred. Private `.env` is ignored and untracked; current database credential values were absent from the Git index and relevant versionable working files in the acceptance-recording review. See [responsibility-based commit commands](phase03-03-commit-plan.md). Earlier preparation/blockage
checkpoints below are historical where superseded by this entry.

## Current endpoint migration preparation — 2026-12-27

**CODEX ASSISTED — preparation only.** Windows IPv4/IPv6 exclusions include
55404–55503; the former 55432 mapping cannot publish. Port **15432** is outside both
exclusion lists, has no listener and passed an exclusive temporary loopback bind.
Compose/default/helper/test endpoint edits are prepared for `127.0.0.1:15432 -> 5432`;
an external-volume override requires the exact existing initialized volume. Existing
container/image/volume/PGDATA and cluster identifier were inspected; no resource was
changed and no offline tests repeated. Private `.env` still needs owner-only port
edits after approval. Recreation and the revised exact isolated execution endpoint
require owner review; full read-only preflight must pass before migrations/grants/tests.

**Accepted owner decisions:** explicit workspace grants for every human, including
owners/admins; HTTP adapters deferred to 03.08, successful linking and global status
management deferred to separately authorized v0.7 lifecycle work with all security
gates preserved. Earlier pending-decision/55432 notes below are historical. See the
[controlled procedure, complete reference inventory and rollback plan](postgres-host-port-migration.md).

## Latest verification attempt — 2026-12-27

**Resumed at 14:09 UTC:** unchanged reviewed hashes match; elevated read-only preflight
still fails and TCP `127.0.0.1:55432` refuses with 10061. No live operations ran.
Fresh checks: **275 passed, 78 deselected**, one warning, 14.72 s; Ruff/format/mypy,
42-package compatibility and 43-package offline lock checks pass. Database-inclusive
regression and the success-dependent 03.04 plan remain blocked. No preparation was
repeated; see the resumed section of the [verification report](phase03-03-final-verification-attempt.md#resumed-verification--2026-12-27-1409-utc).

**CODEX ASSISTED — blocked before live execution.** The owner conditionally accepted
ADR 0011's locking direction and authorized the unchanged reviewed isolated migration,
grants and tests only after successful safety checks. All three hashes match, but
read-only SQL preflight failed in restricted and elevated execution; TCP loopback
55432 refused connections with Windows 10061. No actual target/owners/revision/ACLs
were verified, and no migration, grant, database test or development operation ran.
Fresh offline checks: **275 passed, 78 deselected**, one existing warning; **353
collected**; Ruff/format (58 files), mypy (38 files), uv compatibility (42 packages)
and offline lock check (43 packages) passed. Full live regression remains unrun.
Workspace policy and lifecycle scope remain undecided; no 03.04 authorization.
See the [evidence, acceptance checklist and resume plan](phase03-03-final-verification-attempt.md).

## Current preparation checkpoint — 2026-12-27

**CODEX ASSISTED — prepared for owner review, not live verified.** The receipt revision is now on the executable Alembic path under explicit preparation authorization. The proposed runtime user UPDATE grant is replaced by execution of a fixed actor-lock function; see [proposed ADR 0011](adr/0011-constrained-provisioning-lock.md) and the [activation review](phase03-03-activation-preparation-review.md). Database fixtures are aligned with the prepared head and require separate exact-target approvals. No live migration, grant, database test or development connection ran. Linking/status/API scope and workspace-policy conflicts still require owner decisions. The older boundary/evidence below is historical where superseded by this checkpoint.

Historical boundary at that checkpoint: **Phase 02 — owner accepted and locally verified. Phase 03.01 architecture accepted. Phase 03.02 bearer-token authentication owner accepted with explicit residual gates for token-type validation, JWKS response-size/global refresh bounds, and deployment/proxy log-redaction verification. Phase 03.03.1 and 03.03.2 local verification owner accepted. Phase 03.03.3 organization provisioning implemented/offline verified for review; migration/grants/live execution unapproved.** Only the earlier five SELECT/four INSERT account-column privileges were approved in `pipesentinel_test`; organization grants were not applied. Linking, status mutation, general RBAC/RLS, public/API integration and later stages remain unauthorized. No production-readiness or tenant-isolation claim. See [organization review](phase03-03-organization-provisioning-review.md). This historical checkpoint is superseded by the current Phase 03.04 acceptance recorded at the top of this file.

## Phase 03.03.3 organization implementation — 2026-12-25

Interrupted work was audited across all ten edited files before continuing. Existing
policy/schema/repository/transaction logic and all 54 initial passing focused tests
were retained. Completed offline migration/model checks and SQL artifacts, exact
column grant proposal, 16 prepared PostgreSQL cases and the architecture/review guide.
Fixed exact CHECK-name freezing, same-actor lock revalidation and potential input-
bearing Pydantic serializer warnings; no unrelated implementation was replaced.

**Actual verification:** **266 non-integration tests passed, 63 deselected**, one
existing Starlette/HTTPX warning. **72 focused organization/proposal cases passed**;
**329 cases collected** overall, including **16 organization PostgreSQL cases** not
executed. Ruff lint/format (**56 files**), mypy (**38 source files**), uv compatibility
(**42 packages**) and offline lock check (**43 packages**) pass. See the review for
commands, elapsed time/output-recovery caveat, permissions and owner checklist.

The proposed additive receipt migration remains under `backend/migrations/proposals`;
executable Alembic head stays **0001_foundation**. Model metadata now includes the
pending receipt table, so it is intentionally ahead of the approved database and
must not be called schema-compatible yet. Read-only `pipesentinel_test` review
confirmed the receipt table absent and proposed org/row-lock capabilities denied.
No DDL, grants, database writes, Docker changes, `.env`/credential/dependency changes,
commit or push occurred in this resume.

Default-deny organization admission is independent of account admission. Ownership
comes from the active resolved principal, locked/rechecked in the same transaction.
Organization/owner/actor-scoped receipt are inserted atomically; identical retries
reuse IDs, changed payload/slug collisions deny, and only exact receipt uniqueness
conflicts permit bounded whole-transaction retry. These are unit/offline-verified
properties; PostgreSQL concurrency/durability remains unverified until approval.

**Owner gate:** review [ADR 0010](adr/0010-organization-provisioning-receipts.md), the
proposal/SQL/grants and checklist. Separate approval is required for test-only
activation/execution and synthetic cleanup. Existing baseline integration fixtures
must be aligned with the new head/table count/ACL matrix at that step without
weakening assertions. Do not run a database-inclusive full suite or claim completion
before those gates. No public endpoint or later lifecycle/organization-management
phase was started.

## Owner-accepted Phase 03.03.2 database verification — 2026-12-25

**Verified:** both canonical logins authenticated to `pipesentinel_test`; target,
revision **0001_foundation**, expected ownership/inventory, restricted roles/no
memberships and empty domain tables passed preflight. Only the two separately
approved INSERT column grants were applied. The earlier five SELECT privileges
remained restricted; no whole-table, UPDATE, DELETE or administrative access was added.

**Actual tests:** all **11 provisioning integration cases passed**, then the complete
suite passed **241 tests, zero skips**, with one existing Starlette/HTTPX warning.
The full suite contains **47 PostgreSQL cases** and 194 non-integration cases.
The eight-session race yielded exactly one account/identity, seven exact unique
conflicts, one common user ID and no orphans/memberships. Faults after either INSERT
rolled back all rows; retry, default denial, lost-response behavior and suspended/
archived preservation passed. Three-attempt exhaustion is unit-tested; no live
network-failure/commit-ambiguity experiment is claimed.

All nine domain tables were confirmed empty after the 11-case run and before the
guarded full-suite migration roundtrip. It recreated only empty isolated test tables,
restored only the two approved SELECT and two approved INSERT grants, and passed.
Actual runtime denial tests returned **42501** for 14 unauthorized reads/inserts/
updates/deletes, including explicit email/ID/status inserts and identity reassignment.
Fresh post-suite inspection confirmed **ten migrator-owned tables**, **0001_foundation**,
**nine empty domain tables**, exactly five SELECT/four INSERT columns, no other
column/table privileges, no schema CREATE or database CREATE/TEMP for runtime, no
PUBLIC table/column grants and zero test-migrator default-ACL entries. RLS remains absent.

Ruff lint/format (**48 files**), mypy (**33 source files**), uv compatibility
(**42 packages**) and offline lock check (**43 packages**) pass. A targeted permission
case rerun after a cosmetic lint fix also passed. The runner checked `.env` unchanged
during the provisioning run, and `.env`/manifest/lock unchanged during the full run.
No development database connection/change, credential edit, Docker infrastructure
operation, package installation, commit or push occurred.

The [review report](phase03-03-account-provisioning-review.md) contains commands,
effective permissions, cleanup/concurrency evidence, remaining limitations and separate
conventional commit proposals. ADR 0009 remains proposed for owner design review;
successful isolated tests do not enable production admission or an endpoint. Stop at
Phase 03.03.2 before organization provisioning or other later work.

## Historical Phase 03.03.2 implementation checkpoint — 2026-12-25

**Implemented for review:** immutable server-owned exact issuer/subject admission,
default denial, atomic user/identity creation, exact unique-constraint whole-transaction
retry (three attempts), existing inactive-account denial, profile preservation and
sanitized errors. No policy is configured/enabled in the application and no endpoint
was added. [Proposed ADR 0009](adr/0009-account-provisioning-admission.md) records the
admission decision and tradeoffs. Existing models/defaults/constraints suffice; no
migration or new dependency is proposed.

**Actual verification:** 43 new unit cases plus all existing non-integration tests:
**194 passed, 47 deselected, one existing warning**. Combined focused resolver/
provisioning run: **80 passed**. Ruff lint/format (**48 files**), mypy (**33 source
files**), uv compatibility (**42 packages**) and offline lock (**43 packages**) pass.
**11 new PostgreSQL cases are prepared/collected, not executed**; they include an
eight-session race, rollback, retries and inactive accounts using runtime credentials
after approval. The 36-case/187-test baseline below was accepted by the owner but
was not rerun as a database-inclusive suite in this slice.

Read-only canonical runtime inspection of `pipesentinel_test` confirms all four
proposed INSERT columns remain inaccessible and the existing five SELECT columns
remain available. The new integration fixture requires explicit exact-target grant
and committed-test-write approval; no migration, grant or database write ran here.
Only proposed INSERT(display_name) on users and INSERT(user_id,issuer,subject) on
identities are requested, plus isolated synthetic setup/provisioning/cleanup tests.
See the report for exact SQL and the complete approval scope. Root `.env`, credentials,
development database, Docker infrastructure and dependencies were preserved.

**Next gate:** owner reviews code/admission ADR and separately approves or rejects
the live test-database operations. Atomicity/concurrency/runtime INSERT behavior
remains PostgreSQL-unverified. No later phase, commit or push is authorized.

## Owner-accepted Phase 03.03.1 verification — 2026-12-25

**Verified:** both canonical database settings now exist in the saved root `.env`.
Both runtime and migrator authenticated to **pipesentinel_test** using canonical
values with only the database name replaced in memory. Actual target, restricted
roles/no memberships, revision **0001_foundation**, expected owners, ten-table
inventory and nine empty domain tables passed preflight. No development connection
was opened and existing grants were not redundantly reapplied before testing.

**Executed:** all **36 PostgreSQL integration cases passed** (26 foundation + 10
identity cases), then the complete suite passed **187 tests, zero skips**, with one
existing Starlette/HTTPX warning. Unsafe-target/offline migration tests and the guarded
empty-table migration roundtrip passed. Runtime SQL denied unauthorized columns,
unrelated/version tables and INSERT/UPDATE/DELETE with SQLSTATE **42501**.

Both test runs recreated only guarded empty test tables and restored only the same
two approved column grants afterward. Fresh post-suite connections confirmed
**0001_foundation**, ten migrator-owned tables, nine empty domain tables, exactly
five runtime column SELECT grants, no column-write/whole-table domain privileges and
no runtime schema CREATE. Test migrator default-ACL entries: zero. RLS remains absent.

Ruff lint/format (**44 files**), mypy (**31 source files**), uv installed-package
compatibility (**42 packages**) and offline lock check (**43 resolved packages**)
passed. Whitespace and local document links passed. No dependency/lock update,
`.env`/password change, development database operation, Docker infrastructure change,
commit or push occurred. Only this status and the review were edited in the final
resume. Separate conventional commit commands are in the review.

**Evidence limit:** populated identity resolution uses the rollback-bound migrator
fixture. Runtime coverage proves authentication, projection execution on an empty
lookup, exact effective privileges and actual denial statements; it does not claim
a populated-row end-to-end runtime/API flow. Authentication residual gates and
RBAC/tenant-context/RLS/shared-deployment gates remain open. Stop before 03.03.2.

## Historical resumed checkpoint — 2026-12-25

**Verified:** existing PipeSentinel PostgreSQL container is healthy, Docker
client/server 29.7.2, loopback 55432 reachable. Canonical migrator credentials
authenticated directly to `pipesentinel_test` after changing only the target database
name in memory. Revision `0001_foundation`, expected database/schema/table owners,
both restricted roles/no memberships, exact ten-table inventory and nine empty
domain tables were verified. No development connection was made.

The two approved SELECT grants were applied and committed **only in `pipesentinel_test`**.
Effective catalog checks confirm identity issuer/subject/user_id and user id/status
are the only readable columns, no column-write privileges, and no whole-table
privileges across `app`. Actual runtime authentication and SQL permission tests remain
pending because `PIPESENTINEL_DATABASE_URL` is still absent from process/user/machine
environment and root dotenv in this session. No legacy fallback was used to connect;
owner clarification of its secure local setting source is pending.

Rerun: **151 non-integration tests passed, 36 deselected, one existing warning**;
Ruff lint/format (44 files) and mypy (31 source files) pass. uv 0.13.13 compatibility
check passes for **42 installed packages**; offline lock check resolves **43 packages**.
The full database-inclusive suite and all 36 PostgreSQL cases have **not** executed
in this resume attempt. The detailed report preserves exact commands and limitations.
No `.env`, credential, dependency, development database or Docker infrastructure
change, commit or push occurred. Phase 03.03.1 is not yet complete.

## Historical Phase 03.03.1 checkpoint — 2026-12-24

**Verified:** project Python 3.13.18 executes. Docker CLI 29.7.2 exists at its per-user
DockerDesktop path, but the configured Linux engine pipe is absent; container state
cannot be inspected. Loopback PostgreSQL port 55432 refuses TCP connections (Windows
10061), including outside the sandbox. Canonical migrator configuration is present;
canonical runtime `PIPESENTINEL_DATABASE_URL` is absent from process/dotenv. Legacy
aliases were not used for a connection; credentials and `.env` were preserved.

uv 0.13.13 runs using its installed per-user Python Scripts path with escalation:
**42 installed packages compatible**, offline lock check **43 resolved packages**.
Non-integration pytest: **151 passed, 36 deselected, one existing warning**. All
**36 integration cases collect**, but none executed in this checkpoint. Ruff
lint/format (44 files) and mypy (31 source files) passed again after test-preparation
refinements; whitespace/local-link checks passed. Final pytest rerun was 151 passed,
36 deselected and one warning in 4.50 seconds. These are not a passing full suite.

**Blocked:** actual `pipesentinel_test` target/revision/role/owner verification,
both approved column grants, effective permissions/negative SQL and the complete
database-inclusive suite. No development database operation, migration, grant,
Docker lifecycle action, package installation, commit or push occurred. Only tests
were refined to preserve the exact approved grants after an empty-test-schema
roundtrip and assert narrow ACLs plus actual permission denials.

Owner must make the existing Docker engine/container and canonical runtime setting
available securely before database work can resume. The approved grants remain
limited to identity issuer/subject/user_id and user id/status in `pipesentinel_test`;
approval does not imply they were applied. All database state/privilege rows in the
historical checkpoint below describe earlier evidence, not a live inspection today.

## Historical accepted foundation evidence

| Classification | Current evidence |
|---|---|
| Implemented and locally verified | Canonical/legacy settings aliases; pooled synchronous engine and request-scoped sessions; FastAPI lifespan, liveness/readiness; nine typed ORM models; initial Alembic upgrade; restricted current table privileges. |
| Verified database state | `pipesentinel` and isolated `pipesentinel_test` each contain nine domain tables plus `app.alembic_version`, at `0001_foundation`. ORM/schema comparison passes. Both have zero domain rows after verification. |
| Verified tests | **109 passed, zero skipped, one existing Starlette/HTTPX warning** in the final complete suite, including all **26 PostgreSQL integration cases**. Empty-table downgrade/upgrade ran only in `pipesentinel_test`. |
| Verified quality | Ruff lint/format pass (32 Python files); mypy passes (23 source/migration/script files); 38 installed packages compatible; offline lock check succeeds (39 resolved packages); `git diff --check` passes. See [complete review](phase02-review.md). |
| Phase 03.02 accepted | PyJWT 2.15.1 and cryptography 51.0.1 locked/installed; 140 full-suite tests passed with 26 PostgreSQL cases and one existing warning; Ruff, format, mypy, lock check and package check pass. Access-token type, JWKS response-size/global refresh bounds, and deployment/proxy log redaction remain unverified. |
| Not implemented | OIDC provider deployment/browser login session; account/organization provisioning, linking and status mutation; RBAC/workspace permission enforcement; machine authentication; trusted tenant context and RLS. External account resolution now exists separately, with database verification pending. Relational constraints and token verification do not establish tenant isolation. |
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
