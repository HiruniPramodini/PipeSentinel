# Controlled PostgreSQL host-port migration

**Completed verification supersedes historical gates below, 2026-12-27:** owner-approved 15432 recovery and isolated migration/grants succeeded. All 78 PostgreSQL cases and 353 full-suite tests pass; the owner formally accepted the reviewed scope on 2026-12-27. See [final evidence and recorded scoped acceptance](phase03-03-acceptance-review.md). The earlier preparation/failure narrative is preserved; 03.04 implementation remains unauthorized.

**CODEX ASSISTED — prepared for owner review, 2026-12-27.** Proposed endpoint:
`127.0.0.1:15432 -> container 5432`, on the existing PostgreSQL cluster and volume.
No recreation, shutdown/start, volume change, database operation, migration or grant
has been executed. Private `.env` and credentials are unchanged. Phase 03.04 remains
gated on Phase 03.03 verification. No commit or push was performed.

## Verified availability and existing resources

**User-reported cause, independently corroborated:** IPv4 and IPv6 TCP exclusion
tables both contain **55404–55503**, including 55432. Neither excludes **15432**.
`Get-NetTCPConnection` found no listener on 15432. An exclusive IPv4 bind to
`127.0.0.1:15432` succeeded and was immediately closed without starting a service.
Availability is time-dependent: repeat these checks immediately before recreation.
No Windows exclusion or firewall configuration was changed.

| Existing resource | Verified value |
|---|---|
| Compose project / service | pipesentinel-dev / postgres |
| Container | pipesentinel-dev-postgres-1 |
| Current container ID | 86191f20ba951a4e79f5e8061f9d8897ee534f0d54e5213393211dec8ca0e3a5 |
| Current state | running, healthy; configured 55432 mapping has no active publication |
| Existing local postgres:18 image ID | sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328 |
| Volume | pipesentinel-dev_postgres_data; local driver; scope local |
| Volume labels | project pipesentinel-dev; Compose volume key postgres_data |
| Mount | named volume, read/write, destination /var/lib/postgresql |
| PGDATA / PG_VERSION | /var/lib/postgresql/18/docker / 18 |
| PostgreSQL system identifier | 7719116644299812907 |
| Existing network | pipesentinel-dev_default |
| Runtime settings | restart unless-stopped; 768 MiB; 1 CPU |

The container image and local `postgres:18` tag resolve to the same image ID.
Privately compared rendered Compose POSTGRES_DB/USER/PASSWORD with the existing
container: all match, without printing values. Resource/restart settings also match.
The named volume contains the initialized cluster; this procedure must reattach it
at the same destination with the same image/PGDATA. The existing cluster contains
the development and isolated test databases; replacing a host publication must not
initialize, recreate, migrate or restore either database.

## Minimal prepared changes and complete old-port inventory

| Files/settings identified with 55432 | Treatment |
|---|---|
| infra/docker/compose.yaml | Default host port changed to 15432; loopback and target 5432 unchanged |
| .env.example, POSTGRES_HOST_PORT | Placeholder template changed to 15432 |
| backend/scripts/check_db_connection.py | Manual connectivity helper changed to 15432; do not run it as the isolated preflight, because it targets development |
| backend/tests/integration/_organization_contract.py | Exact isolated-target port guard changed to 15432 |
| backend/tests/integration/test_postgres_account_provisioning.py | Exact port expectation changed to 15432 |
| backend/tests/integration/test_postgres_organization_provisioning.py | Exact port expectation changed to 15432 |
| backend/tests/test_config.py | Synthetic URL changed for endpoint consistency |
| backend/tests/test_database_aliases.py | Both synthetic URL fixtures changed |
| backend/tests/test_database_safety.py | Synthetic URLs changed; mismatched-port negative case now uses 15433 |
| backend/tests/test_migrations.py | Offline synthetic URLs changed; frozen migration operations/artifact unchanged |
| docs/operations.md | Prepared endpoint updated; isolated test is the existing database on the same server, not a new port/instance |
| docs/development-environment.md | Current preparation notice/table updated; old execution narrative retained as history |
| docs/development-status.md | New pending endpoint/accepted-decision checkpoint; historical observations retained |
| docs/phase02-database-approval.md, docs/phase02-review.md | Historical 55432 execution evidence retained |
| docs/phase03-03-account-provisioning-review.md | Historical 55432 evidence retained |
| docs/phase03-03-identity-resolution-review.md | Historical availability/blocked/connection evidence retained |
| docs/phase03-03-activation-preparation-review.md | Old 55432 target plan is superseded only by this pending endpoint proposal; original hashes remain review evidence |
| docs/phase03-03-final-verification-attempt.md | Historical refusal/old target and then-pending owner decisions retained, with current supersession notice |
| docs/phase03-baseline-audit-2026-12-27.md | Original 55432 proposal retained as history |
| Private root .env | Five identified settings require owner-only edits below; no values copied here |

Added [compose.port-migration.yaml](../infra/docker/compose.port-migration.yaml) is an
execution-time guard, not a new storage resource. It marks the **exact existing**
volume as external and names it explicitly. With this override Compose must refuse
to allocate replacement storage if that volume is absent. Ordinary base Compose
behavior is unchanged apart from the default host port.

`run_postgres_tests.py`, settings loaders, Alembic environment and generic test-target
validator have no hardcoded 55432. They consume configured URLs; no change is needed.
The former private in-memory preflight parent also fixed port 55432: the resumed
parent must enforce **15432** after endpoint approval, never reuse that old guard.
No schema migration/grant artifact is changed by the endpoint patch.

Inventory covered tracked files plus the current untracked preparation files,
private dotenv setting names and matching process/User/Machine environment names.
No matching persisted User/Machine or process endpoint override was observed in that
inspection. A future shell/IDE can have stale settings, so recheck before activation.
Unrelated untracked files were preserved. Never dump all environment values.

## DO IT YOURSELF — private environment edits after procedure approval

In root `.env`, the owner must change only:

- `POSTGRES_HOST_PORT`: 55432 to **15432**.
- Port component of `PIPESENTINEL_DATABASE_URL` and
  `PIPESENTINEL_MIGRATION_DATABASE_URL`: **15432**.
- Port component of existing legacy `DATABASE_URL` and `MIGRATION_DATABASE_URL`:
  **15432**, so legacy tools cannot silently keep the excluded endpoint.

Preserve each URL's scheme, username, encoded password, host, database name and any
other accepted components exactly. Do not regenerate credentials, rename databases,
or copy secrets to documentation. No test URL was present in the inspected dotenv;
if separately exported test URLs exist in an executing shell, their port must match
15432 and their database remain exactly pipesentinel_test. Do not globally rewrite
unrelated settings. The agent has not edited the private file.

## Safe recreation procedure — requires explicit owner approval

**Scope requested:** one replacement of existing Compose service postgres in project
pipesentinel-dev, retaining the exact existing image, network and initialized named
volume. This causes a short interruption of that existing database service. Reuse of
storage is not a backup or proof of disaster recovery; no backup/restore was run.

Before any mutation:

1. Recheck Windows exclusions, no listener and exclusive bind on 15432; close the
   test socket. Stop if the port is unavailable or newly excluded.
2. Inspect the exact existing container, network and volume above. Verify PG_VERSION
   18, PGDATA and system identifier. Stop if anything is absent/different; never
   substitute a fresh volume or different project name.
3. Confirm local postgres:18 still resolves to the recorded image ID. No pull,
   build, image upgrade or tag change is authorized. Privately compare resolved
   database environment with the existing container again; stop on any difference.
4. Owner completes only the private endpoint edits above. Privately render the two
   Compose files with explicit project name. Require exactly one PostgreSQL port:
   host_ip 127.0.0.1, published 15432, target 5432; same mount and exact external
   volume name; same image/restart/resources/healthcheck and database credentials.
   Do not print the full render because it contains secrets.
5. Ensure no test/API/worker writers are active during the replacement. Record a
   read-only pre/post cluster/database/role inventory through the existing local
   administrative path if needed; never select password verifiers or alter grants.
   If that read-only inventory cannot be obtained, stop for review rather than
   changing authentication. No administrative credential reset is authorized.

Only after owner approval and those checks, from repository root in **CMD**:

```cmd
set "PS_DOCKER=C:\Users\hirun\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe"
"%PS_DOCKER%" compose --env-file .env -p pipesentinel-dev -f infra/docker/compose.yaml -f infra/docker/compose.port-migration.yaml up -d --no-deps --no-build --pull never --force-recreate --timeout 60 --wait --wait-timeout 90 postgres
```

No `down`, volume removal, orphan removal, new initialization script, global cleanup,
exclusion removal or unrelated resource operation is included. The override prevents
missing-volume allocation. A new container ID is expected; the PostgreSQL cluster
system identifier, data volume and data path must remain the same.

Post-recreation read-only acceptance checks, before any SQL migration/grant/test:

```cmd
"%PS_DOCKER%" compose --env-file .env -p pipesentinel-dev -f infra/docker/compose.yaml -f infra/docker/compose.port-migration.yaml ps -a
"%PS_DOCKER%" port pipesentinel-dev-postgres-1
"%PS_DOCKER%" inspect pipesentinel-dev-postgres-1 --format "Image={{.Image}} Mounts={{json .Mounts}} Ports={{json .NetworkSettings.Ports}}"
"%PS_DOCKER%" exec pipesentinel-dev-postgres-1 pg_controldata /var/lib/postgresql/18/docker
```

Require healthy state, `5432/tcp -> 127.0.0.1:15432`, a Windows loopback listener,
successful TCP connect, unchanged image/volume/mount/PGDATA/system identifier, and
matching read-only database/role inventory. Do not publish pg_controldata or database
inventory unnecessarily. Stop on mismatch; do not invoke setup_test_database.sql or
an init/restore path to repair it.

Then repeat the **complete read-only isolated preflight** on 15432 with both restricted
logins, privately derived URLs targeting only pipesentinel_test: actual identity,
owners, flags/memberships, expected 0001 revision, ten owned tables/nine empty domain
tables, exact prior five SELECT/four INSERT columns, zero UPDATE/broad/PUBLIC/default
grants, no unexpected functions/RLS, no runtime CREATE/TEMP, and unchanged reviewed
migration/grant hashes. Development must not be the preflight or migration target.
No migration/grant or any of the 78 database tests runs before this passes and the
owner approves the revised exact endpoint/execution scope. The prior 55432 plan must
not silently authorize a different target. Full live verification still precedes 03.04.

## Rollback and failure handling

- Before recreation, rollback means restoring only the prepared port edits and
  owner-edited URL ports; leave running container and storage untouched. Do not use
  blanket Git reset/checkout, because unrelated preparation changes already exist.
- If recreation fails, preserve the exact volume and existing/replacement container
  state. Inspect status, ports and mount without dumping unrestricted logs. Do not
  repeatedly recreate, remove storage, initialize a fresh database or change secrets.
- If 15432 works but a client is stale, retain the working database/volume and correct
  only that client's approved endpoint. No database rollback is needed for port-only
  changes. No SQL migration has been authorized by this procedure.
- **55432 is currently excluded.** Returning to it does not restore connectivity.
  Do not remove exclusions. A return to that port is possible only if it is later
  independently verified unexcluded/free and the owner separately approves the
  mapping/client rollback. Reuse the same two-file/project/image/volume guarded
  recreation with only the approved host port overridden. Do not choose a third
  port without a new availability/target review.

## Accepted owner decisions

**Accepted, explicitly confirmed by the owner:** every human, including organization
owners and administrators, requires an explicit workspace grant for pipeline and
incident data access. Organization roles grant reviewed organization-management
actions only. Broad owner/admin data-access wording and the database action matrix
are reconciled; no authorization implementation is added by this patch.

**Accepted scope deferral:** HTTP lifecycle adapters are future **03.08 protected
management-route work**. Successful identity linking and global status-management
workflows are future **v0.7 organization/identity lifecycle work**, requiring separate
implementation authorization and their proof/session, one-use intent, operator
authority, audit and concurrency-safe owner-continuity gates. Inactive-state denial,
verified ownership, default-deny admission, atomic provisioning and real concurrency/
rollback tests remain mandatory in the current slice. Deferral does not enable
public/shared access or waive 03.02/RBAC/RLS/audit/recovery requirements. Owner-change
actions in 03.04 still require last-owner protection if implemented there.

## Validation and approval gate

Executed availability/resource diagnostics, read-only Compose rendering and static
validation only. Ruff lint/format checks passed for the eight endpoint-edited Python
files; syntax, documentation file targets and whitespace checks passed. No old 55432
literal remains in executable backend/Compose/template files. All three reviewed
migration/grant artifact hashes remain unchanged. A
process-only POSTGRES_HOST_PORT=15432 override rendered the prepared mapping and
external-volume guard successfully without editing `.env`. No pytest suite was
repeated. No recreation, SQL, credential change or exclusion modification ran.

**Owner approval needed:** review the exact two-file Compose procedure, short service
interruption, exact image/volume/system identifier, private endpoint-only edits and
post-recreation stop conditions. Approve recreation separately from subsequent
isolated SQL execution. The agent stops here.

References reviewed **2026-12-27**: [Compose up options and recreation](https://docs.docker.com/reference/cli/docker/compose/up/)
and [external named volumes](https://docs.docker.com/reference/compose-file/volumes/#external).
Docker documents that external volumes are not created and missing ones cause an
error; upstream semantics do not prove the local recreation has succeeded.
