# Phase 03.03 first slice: identity resolution review

## Phase 03.03.1 completed verification — 2026-12-25

**CODEX ASSISTED / REVIEW AND VERIFY — local verification passed; awaiting owner
review.** This checkpoint supersedes the earlier runtime-configuration blockers below.
It does not authorize Phase 03.03.2, account/organization provisioning, identity linking,
status mutation, API integration, public exposure or deployment.

### Authentication, target and existing privileges

Both canonical keys were read privately from the saved root `.env`:
`PIPESENTINEL_DATABASE_URL` and `PIPESENTINEL_MIGRATION_DATABASE_URL`.
Only the database name was changed in memory to `pipesentinel_test`; no development
database connection was opened. The existing target validator confirmed matching
loopback endpoints, port 55432, expected logins, no query overrides and exact test
consent. Both actual logins authenticated to **pipesentinel_test**:
`pipesentinel_app` and `pipesentinel_migrator`. Restricted role flags/no memberships,
revision **0001_foundation**, database owner `pipesentinel_admin`, schema/table owner
`pipesentinel_migrator`, expected ten-table inventory and nine empty domain tables
passed preflight.

Existing grants were inspected, **not reapplied at startup**. Runtime effective
privilege checks confirmed only:

- `app.user_identities`: SELECT issuer, subject, user_id.
- `app.users`: SELECT id, status.

No whole-table SELECT or mutation privileges were present. No grants were expanded.
Each test run included the existing guarded empty-table downgrade/upgrade against
the isolated target. Recreated tables lose column ACLs, so the reviewed test restores
only these same two approved grants after that recreation, gated by the exact-target
identity-read approval marker. That necessary restoration occurred once per run;
there was no standalone redundant grant step or development migration.

### Actual executed results

Commands below ran from `backend` using the existing project interpreter and guarded
runner. A short-lived Python parent read the two canonical saved-dotenv values,
validated the test URLs, pinned both canonical child-process settings to the test
database, removed process legacy aliases, and set
`PIPESENTINEL_TEST_IDENTITY_READ_APPROVED=pipesentinel_test`. The runner supplied the
explicit test URLs privately to pytest. Credentials never appeared in arguments,
outputs or documentation. No configuration file was written.

| Check | Actual result |
|---|---|
| `.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -m integration -q -p no:cacheprovider --basetemp=.pytest-tmp-phase03-03-1-integration --tb=short` | **36 passed, 151 deselected, zero skipped**, one existing warning, **3.87 s** |
| `.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -q -p no:cacheprovider --basetemp=.pytest-tmp-phase03-03-1-full --tb=short` | **187 passed, zero skipped**, one existing warning, **14.18 s** |
| `.venv\Scripts\python.exe -m ruff check src tests migrations scripts` | Passed |
| `.venv\Scripts\python.exe -m ruff format --check src tests migrations scripts` | Passed; **44 files already formatted** |
| `.venv\Scripts\python.exe -m mypy src migrations scripts` | Passed; **31 source files** |
| Installed uv executable: `pip check` | **42 packages checked, all compatible** |
| Installed uv executable: `lock --check --offline` | Passed; **43 packages resolved**, no lock rewrite |
| Fresh post-suite database inspection | Revision, table ownership, empty rows and exact runtime privilege matrix preserved |
| `git diff --check` and review/status local-link checks | Passed; LF/CRLF conversion warnings only |

uv was run at the existing per-user
`C:/Users/hirun/AppData/Local/Programs/Python/Python313/Scripts/uv.exe` path with the
required executable access. No dependencies were installed or synchronized.
The existing Starlette/HTTPX deprecation warning remains unchanged and is not a test
failure. Package compatibility/lock checks are not a vulnerability scan.

### What the database tests actually proved

- All **26 foundation** and **10 identity-resolution** PostgreSQL cases executed.
  Exact identity resolution, unknown pair/case/whitespace distinctions, inactive
  users, shared email/nonmatching issuer behavior and rollback-only fixtures passed.
- Both runtime and migrator authentication passed. The runtime resolution projection
  executed successfully against the empty mapping lookup and returned the expected
  unknown-account error; it did not fail due to missing SELECT permissions.
- Runtime effective column checks across all domain columns permitted only the five
  approved SELECT columns; column INSERT/UPDATE/REFERENCES remained denied.
  Whole-table SELECT/INSERT/UPDATE/DELETE/TRUNCATE remained denied.
- Actual runtime SQL attempts to read user email, identity ID, organization ID,
  producer secret-verifier and Alembic version were denied with **SQLSTATE 42501**.
  Actual INSERT, UPDATE and DELETE attempts were also denied with **42501**.
- Foundation tests verified schema/metadata alignment, relational constraints,
  commit/rollback and the isolated empty-table migration roundtrip. The full suite
  also passed offline migration SQL, unsafe-target rejection and consent checks.
  No safety assertion was removed to obtain a pass.
- Fresh post-suite connections confirmed **0001_foundation**, **ten migrator-owned
  tables**, **nine empty domain tables**, schema USAGE without CREATE for runtime,
  the exact five column grants, no column writes or whole-table domain privileges,
  and version-table SELECT denial. Migrator default-ACL entry count was **zero**
  in the test database. RLS remains absent; no tenant-isolation claim follows.

### Limits and preserved boundaries

Positive resolution of populated identities was exercised through the rollback-bound
migrator fixture; the runtime case verifies login, exact ACLs, projection execution
and actual denial statements on the empty database. This suite does **not** establish
a populated-row end-to-end runtime account/API flow. That distinction remains visible
rather than turning migration-role test success into a broader runtime claim.

No implementation/test files changed during this final resume; only this review and
development status were updated. Root `.env`, passwords, development database,
Docker infrastructure, dependency manifest/lock and unrelated owner changes were
preserved. No account was provisioned, no API was exposed, and no commit/push occurred.
Existing authentication gaps remain: access-token type validation, JWKS response
size/global refresh policy and deployment/proxy log redaction. RBAC, tenant context,
RLS and production/shared-deployment gates remain later work.

**DO IT YOURSELF / INTERVIEW READY:** explain (1) column SELECT versus whole-table
SELECT, (2) why the runtime receives no INSERT/UPDATE/DELETE, (3) why the empty-table
roundtrip needs the exact grants restored, (4) how the test and development targets
are kept separate, and (5) which positive lookup cases used migrator versus runtime.
Acceptance: name all five readable columns and explain why 187 passes do not prove
tenant isolation. Owner review is next; stop before Phase 03.03.2.

### Separate proposed conventional commits

Run only after review and inspecting existing staged content. These commands group
the already-uncommitted first-slice work; no blanket staging or automatic commit is
authorized. The previous historical commit suggestions below are superseded by this
grouping for the final verified state.

```text
git add backend/src/pipesentinel/identity/errors.py backend/src/pipesentinel/identity/repository.py backend/src/pipesentinel/identity/services.py backend/tests/test_identity_resolution.py
git diff --cached --check
git diff --cached
git commit -m "feat(identity): resolve existing accounts from verified principals"

git add backend/tests/integration/test_postgres.py backend/tests/integration/test_postgres_identity_resolution.py
git diff --cached --check
git diff --cached
git commit -m "test(identity): verify PostgreSQL resolution and scoped runtime privileges"

git add docs/phase03-03-identity-resolution-review.md docs/development-status.md
git diff --cached --check
git diff --cached
git commit -m "docs(identity): record completed phase 03.03.1 verification"
```

The earlier lifecycle plan remains a separate untracked design document for its own
owner-reviewed documentation commit. Do not accidentally include unrelated edits.

## Resumed Phase 03.03.1 checkpoint — 2026-12-25

**CODEX ASSISTED / REVIEW AND VERIFY — partially executed, not complete.**
The owner reported Docker/container startup and runtime configuration availability,
and reaffirmed the two isolated column grants and verification scope. Current
observations supersede the earlier Docker/connectivity block below; runtime
configuration remains an unresolved discrepancy.

**Verified environment:** Docker client/server **29.7.2**, existing container
`pipesentinel-dev-postgres-1`, image `postgres:18`, healthy, published only at
`127.0.0.1:55432 -> 5432`. TCP is reachable. No Docker state/resource change was made
by Codex. Project Python remains **3.13.18**; uv **0.13.13** works through the
previously identified per-user executable with escalation.

**Verified preflight through the canonical migrator key:** its configured database
name was changed only in memory to `pipesentinel_test` before connecting. No connection
was made to development. Actual target/login were exactly
`pipesentinel_test` / `pipesentinel_migrator`; revision `0001_foundation`; database
owner `pipesentinel_admin`; `app` and all ten tables owned by `pipesentinel_migrator`;
nine domain tables empty; both app/migrator roles have no superuser, CREATEDB,
CREATEROLE, replication or BYPASSRLS flags and no role memberships. The inventory
matched the nine known domain tables plus Alembic. All five proposed column SELECT
permissions were false before execution.

**Executed and committed in `pipesentinel_test` only**, after repeating actual-target,
revision, schema-owner and restricted-role checks within the grant transaction:

```sql
GRANT SELECT (issuer, subject, user_id)
ON TABLE app.user_identities TO pipesentinel_app;
GRANT SELECT (id, status)
ON TABLE app.users TO pipesentinel_app;
```

In-transaction catalog verification confirmed exactly those five effective SELECT
columns across all `app` columns, including version-table columns. Effective column
INSERT/UPDATE/REFERENCES were false. Whole-table SELECT/INSERT/UPDATE/DELETE/TRUNCATE/
REFERENCES/TRIGGER were false across all `app` tables. These checks use PostgreSQL's
effective-privilege functions, not just ACL text. They prove the catalog permission
matrix as observed by the migrator; **actual runtime-login execution and SQL denial
tests are still pending**. No broader grant, development connection/write, credential
change, `.env` modification or cluster role change occurred.

A fresh read-only migrator connection after commit also confirmed all five approved
SELECT privileges persisted. Tracked/new-report whitespace and local-link checks
passed; Git emitted existing LF/CRLF conversion warnings.

**Remaining blocker:** `PIPESENTINEL_DATABASE_URL` is absent from this session's process,
Windows User/Machine environments, and root dotenv. The root dotenv still contains
the canonical migrator key and both legacy aliases. Only presence/key names were
reported, never credential values. Legacy aliases were not used for a connection.
The owner was asked for the secure local source/path of the canonical runtime setting,
without sending a credential in chat. No runtime login was fabricated from the
migrator URL and no password reset or extra privilege was attempted.

**Executed quality checks:**

| Command from backend | Actual result |
|---|---|
| `.venv\Scripts\python.exe -m pytest -q -m 'not integration' -p no:cacheprovider --basetemp=.pytest-tmp-phase03-03-1 --tb=short` | **151 passed, 36 deselected, one existing Starlette/HTTPX warning**, 7.05 seconds |
| `.venv\Scripts\python.exe -m ruff check src tests migrations scripts` | Passed |
| `.venv\Scripts\python.exe -m ruff format --check src tests migrations scripts` | Passed; **44 files** |
| `.venv\Scripts\python.exe -m mypy src migrations scripts` | Passed; **31 source files** |
| Installed uv executable: `pip check` | **42 packages checked, all compatible** |
| Installed uv executable: `lock --check --offline` | Passed; **43 packages resolved**; no lock/package changes |

The 151-test command includes offline migration and unsafe-target safety tests. It
does not execute the database migration roundtrip. **All 36 PostgreSQL cases, runtime
authentication/actual SQL permission tests, and the complete database-inclusive
pytest suite remain unexecuted in this resume attempt** while the canonical runtime
setting is unavailable. Do not report 187 passes or Phase 03.03.1 completion. The
grants are now applied: no repeated approval is needed, and later execution should
set the existing exact-target identity-read approval marker so the empty-test-schema
roundtrip restores only these two approved grants.

Only this report and development status were updated during this resume attempt;
the implementation and prepared tests were not changed. Separate documentation
commit proposal, after inspecting existing staged content and owner review:

```text
git add docs/phase03-03-identity-resolution-review.md docs/development-status.md
git diff --cached --check
git diff --cached
git commit -m "docs(identity): record isolated grants and remaining runtime verification gate"
```

Keep the earlier proposed implementation/test commits separate; no automatic commit
or push occurred. **DO IT YOURSELF / INTERVIEW READY:** explain why catalog privileges
do not substitute for testing a real runtime login, and why a successful migrator
connection cannot establish that the runtime credential works. Stop before 03.03.2.

## Phase 03.03.1 verification checkpoint — 2026-12-24

**Owner authorized:** apply only SELECT(issuer, subject, user_id) on
`app.user_identities` and SELECT(id, status) on `app.users` to `pipesentinel_app`,
exclusively in existing isolated `pipesentinel_test`, after exact-target/role/schema
verification; run all 36 integration cases and quality checks. This supersedes the
earlier pending-approval wording below. **Execution remains blocked, not completed.**

**Verified observations in this session:**

- Project interpreter executes Python **3.13.18**.
- Docker CLI **29.7.2** is installed at
  `C:/Users/hirun/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe`.
  Ordinary access to that per-user path was denied; escalated read-only execution
  succeeded. Its configured `dockerDesktopLinuxEngine` named pipe does not exist.
  Both `docker version` and filtered `docker ps -a` failed to reach the engine;
  the current container inventory/state is therefore **not verified**. No Docker
  resources were started, stopped, recreated or changed.
- TCP connection to **127.0.0.1:55432** fails with Windows **10061 /
  ConnectionRefusedError**, including an escalated probe. This is a transport failure
  before PostgreSQL password authentication; it does not demonstrate a bad password.
  The missing Docker engine and absent listener are current blockers; the reason
  Docker Desktop's engine is unavailable has not been established.
- Presence-only inspection of process and root dotenv settings found the canonical
  `PIPESENTINEL_MIGRATION_DATABASE_URL` in dotenv, targeting loopback 55432,
  database `pipesentinel`, role `pipesentinel_migrator`. The canonical runtime
  `PIPESENTINEL_DATABASE_URL` is absent in both sources. Both legacy aliases exist
  in dotenv, but **were not used to connect**. No settings/credential values were
  printed, no `.env` edit/password reset occurred, and no runtime connection was
  attempted through a legacy fallback.
- uv **0.13.13** is installed at
  `C:/Users/hirun/AppData/Local/Programs/Python/Python313/Scripts/uv.exe`.
  Escalated execution resolved the earlier access/PATH limitation. From backend,
  `uv pip check` checked **42 packages: all compatible**; `uv lock --check --offline`
  succeeded with **43 resolved packages**. No installation, synchronization or lock
  rewrite occurred.
- Final non-integration pytest rerun after the test-harness refinements:
  **151 passed, 36 deselected, one existing warning** in 4.50 seconds. Integration
  collection found **36 cases**, total **187** tests. Collection is not execution.
  Final Ruff lint passed, format checked **44 files**, and mypy passed **31 source
  files**. Tracked/new-file whitespace checks and both updated documents' local
  links passed; Git emitted LF/CRLF conversion warnings only.

**Not executed:** target database/current-user verification, revision/schema ownership
and role-attribute verification, either GRANT, effective live ACL/negative SQL checks,
the 36 PostgreSQL cases or complete database-inclusive suite. No development database
connection or permission change occurred. Historical database evidence below is not
a fresh inspection. No provisioning/linking/status mutation/API work was started.

**Test preparation changes:** `test_postgres.py` now restores only the two approved
column grants after its existing guarded empty-table downgrade/upgrade, only when
`PIPESENTINEL_TEST_IDENTITY_READ_APPROVED=pipesentinel_test` and the actual database
is exactly `pipesentinel_test`. Otherwise its original closed-ACL behavior remains.
The existing roundtrip deletes only guarded empty test tables; it must not be run
against development. No applied migration was edited. The existing runtime case in
`test_postgres_identity_resolution.py` now checks effective column/table permissions
across all domain tables and actual SQL denials (SQLSTATE 42501) for unauthorized
columns, unrelated/version tables, INSERT, UPDATE and DELETE. These additions do not
increase the 36-case count. They are **prepared, not PostgreSQL-verified**. A grant
must still pass all target/role/schema preflights before either test suite starts.

**Required unblock:** owner starts Docker Desktop and the existing PipeSentinel
PostgreSQL container, and makes the canonical runtime setting available through a
secure local configuration source/process without pasting credentials into chat.
Do not start containers implicitly: that could affect other projects. The two grants
are already approved and do not need repeated approval once the exact authorized
target and preconditions can be verified. Do not claim Phase 03.03.1 accepted until
the grants, effective permissions and full integration suite have executed.

**DO IT YOURSELF / INTERVIEW READY:** explain why a refused TCP connection is different
from password rejection, why installed tools can be invisible to the sandbox, and
why table-level denial tests alone cannot prove a column ACL. Acceptance: identify
the five allowed columns and explain how the roundtrip can erase their privileges.

Separate proposed commands for these verification-preparation changes only, after
owner review, from repository root (no commit/push performed):

```text
git add backend/tests/integration/test_postgres.py backend/tests/integration/test_postgres_identity_resolution.py
git diff --cached --check
git diff --cached
git commit -m "test(identity): verify column privileges and preserve approved test grants"

git add docs/phase03-03-identity-resolution-review.md docs/development-status.md
git diff --cached --check
git diff --cached
git commit -m "docs(identity): record database verification blockers and tool checks"
```

Inspect existing staged files first. The identity-resolution integration module is
currently untracked; that commit would include its original prepared tests as well
as this checkpoint's permission assertions. Earlier first-slice commit proposals
remain below; coordinate staging so no file is committed twice or without review.

## Historical first-slice implementation record

**CODEX ASSISTED — implemented for owner review, 2026-12-24.** The owner's explicit
request authorized implementation of external identity resolution, focused tests and
prepared PostgreSQL coverage. It supersedes the earlier documentation-only boundary
for this slice only. Account provisioning, linking, status mutations, organization
provisioning and later stages remain unauthorized. No new API is exposed.

## Implemented behavior and file responsibilities

| File | Change and reason |
|---|---|
| [errors.py](../backend/src/pipesentinel/identity/errors.py) | Four fixed, sanitized internal failures: account not provisioned, account unavailable, invalid identity state, resolution infrastructure unavailable. They are separate from authentication failures and have no new HTTP mapping. |
| [repository.py](../backend/src/pipesentinel/identity/repository.py) | One parameterized exact issuer/subject SELECT, projected to identity user ID, joined user ID and user status. An outer join detects an orphan mapping instead of silently treating it as unknown. At most two rows are read; ambiguity fails closed. No entity/email/profile loading, autoflush, mutation or transaction ownership. |
| [services.py](../backend/src/pipesentinel/identity/services.py) | Accepts `VerifiedPrincipal`, validates structural identity constraints without rewriting the pair, owns a fresh transaction, checks mapping/status and returns a frozen `ResolvedAccount(user_id)`. It rejects caller-owned transactions/pending changes rather than committing them. SQLAlchemy failures become a sanitized unavailable error after transaction exit. |
| [test_identity_resolution.py](../backend/tests/test_identity_resolution.py) | 37 focused unit cases for active/unknown/inactive/invalid states, exact identity arguments, immutable output, subject boundaries, pending-work rejection, query projection, duplicate mapping and database-error handling. |
| [test_postgres_identity_resolution.py](../backend/tests/integration/test_postgres_identity_resolution.py) | Ten prepared real-PostgreSQL cases: exact/repeated lookup, issuer/subject case and whitespace distinctions, unknown mapping, inactive users, identical email and same subject across issuers, plus runtime ACL contract. The fixture performs no DDL/grants/commits and rolls back all synthetic rows. |
| This review | Records scope, evidence, limitations, proposed privileges and owner learning/commit tasks. |

Existing ORM models, token verifier, principal, dependencies, session factory, API
routes, migrations, dependency manifest and lock were unchanged. Existing owner
changes were preserved, including the earlier lifecycle plan. Root `.env` was not
modified. The existing Settings loader privately read configuration for the requested
read-only connection attempt; credentials and URLs were not printed.

## LEARN FIRST: engineering decisions

Authentication answers which external identity presented valid credentials. Internal
resolution answers which existing account that identity maps to, and whether the
account is active. Authorization later determines permitted actions/resources.
`VerifiedPrincipal` is an internal trust boundary, not an unforgeable Python object:
callers must obtain it from the verifier, never construct it from an HTTP body.
No new API dependency was added because wiring account lifecycle into HTTP is outside
this slice. Existing `/api/v1/auth/me` remains an external-identity endpoint.

OIDC specifies issuer/subject as the stable identity pair; email is mutable and is
not guaranteed unique [OIDC Core section 5.7](https://openid.net/specs/openid-connect-core-1_0.html#ClaimStability)
(reviewed 2026-12-24). The resolver therefore has no email argument or email SELECT.
Equal emails cannot merge accounts. Changing issuer or subject does not recover an
account automatically. The approved OIDC-shaped subject policy is nonblank, ASCII,
maximum 255 characters, excluding control characters. Meaningful surrounding spaces
and case are preserved. Issuer validation here is structural (nonblank string, no
control characters); issuer trust/URL policy belongs to configuration/token verification.
These checks are not signature, token-type or human-subject verification.

Explicit column projections reduce database privilege and privacy requirements.
Loading a complete ORM user would fetch email/profile fields unnecessarily; relying
on view-only relationships would not enforce permission. An outer join allows the
service to distinguish a dangling mapping from no mapping. Existing FK/unique/CHECK
constraints should prevent such states, but service code still rejects ambiguity,
missing/mismatched user IDs and unexpected statuses. Impossible persisted states are
tested using unit doubles, without weakening PostgreSQL constraints to manufacture them.

One fresh transaction fits the repository's synchronous session convention and
avoids accidental commits of caller work. Repositories neither begin nor commit;
the service owns the transaction. SQLAlchemy transaction contexts end on both success
and failure [SQLAlchemy 2.1 transactions](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html)
(reviewed 2026-12-24). This read-only service does not acquire row locks or create
accounts. An alternative is a transaction-neutral resolver inside a larger mutating
service; introduce that only when the next approved use case needs it. Do not resolve
once and reuse the result as durable authorization: active status is observed at
lookup time and can change immediately afterwards. Future mutations must recheck
status within their own reviewed transaction/locking protocol.

## REVIEW AND VERIFY: executed evidence

Commands below ran from `backend` unless stated otherwise. No dependency installation,
migration, live grant, identity-provider operation, Docker operation, commit or push
was performed.

| Check | Actual outcome |
|---|---|
| `.venv\Scripts\python.exe -m pytest tests/test_identity_resolution.py -q -p no:cacheprovider` | **37 passed** in the final focused run |
| `.venv\Scripts\python.exe -m pytest -q -m 'not integration' -p no:cacheprovider --basetemp=.pytest-tmp-identity-resolution --tb=short` | **151 passed, 36 deselected, one warning**, 4.95 seconds in final run |
| `.venv\Scripts\python.exe -m pytest --collect-only -q -m integration -p no:cacheprovider` | **36 integration cases collected**, including the ten new cases; total collection 187. Collection does not execute fixtures or prove database behavior. |
| `.venv\Scripts\python.exe -m ruff check src tests migrations scripts` | Passed after correcting new-test import/context-manager lint findings |
| `.venv\Scripts\python.exe -m ruff format --check src tests migrations scripts` | Passed: **44 files already formatted**, after formatting the new tests |
| `.venv\Scripts\python.exe -m mypy src migrations scripts` | Passed: **31 source files**. This command does not type-check test files. |
| `uv pip check`, `uv lock --check --offline` | **Blocked:** `uv` did not resolve on this shell's PATH. No claim that uv is uninstalled. |
| `.venv\Scripts\python.exe -m uv --version`, `... -m pip check` | Neither module exists in this project environment; no installation attempted. These failures do not establish dependency incompatibility. |
| Supplementary read-only Python metadata check | **42 installed distributions**, **56 applicable project/base requirements**, zero missing/incompatible requirements, zero installed versions absent from `uv.lock`. Used existing `importlib.metadata`, `packaging` and `tomllib`; did not install or change anything. This checks current base markers, not optional extras, lock freshness or vulnerabilities. |
| Read-only runtime ACL probe | Failed inside sandbox and again with escalated execution; no current ACL values obtained. A safe follow-up showed `OperationalError`; connection/configuration details withheld. The cause was not established. |
| `git diff --check` from repository root | Passed for tracked differences; existing auth test files emitted LF/CRLF conversion warnings. All six new files passed no-index whitespace checks; all local links in this review resolve. |

The existing Starlette/HTTPX deprecation warning remains. No dependency change was
made to suppress it. The 151 passing non-integration tests comprise the current
114 prior non-integration cases plus 37 new cases. This is consistent with the
repository's prior 140 total including 26 PostgreSQL cases, but does not independently
reproduce that old PostgreSQL run or erase the owner's earlier 139-test report.

**PostgreSQL behavior is prepared, not verified.** The complete suite was not executed
against PostgreSQL: current connection probing failed, no test target/privilege
execution approval was supplied, and the old full-suite fixture invokes migrations
and an empty-table downgrade roundtrip. Running it would exceed this request's
migration restriction. No SQLite substitute was used. The supplementary dependency
check is limited evidence; authoritative uv consistency/lock freshness checks remain
blocked until the existing uv executable is accessible.

## Exact privilege proposal: separate owner approval required

**Verified source observation:** `0001_foundation` revokes runtime/PUBLIC table
privileges. **Historical repository evidence:** runtime has CONNECT and schema USAGE,
but no domain-table access. **Current live state:** not verified because the
read-only connection failed. Do not mark runtime integration ready.

Resolution needs only these two column SELECT grants:

```sql
GRANT SELECT (issuer, subject, user_id)
    ON TABLE app.user_identities TO pipesentinel_app;
GRANT SELECT (id, status)
    ON TABLE app.users TO pipesentinel_app;
```

No UPDATE, INSERT, DELETE, sequence, ownership, role-membership, CREATE, PUBLIC or
default-privilege change is needed. The earlier plan's larger provisioning/locking
grant matrix does not apply to this read-only slice. PostgreSQL supports column
privileges [PostgreSQL 18 privileges](https://www.postgresql.org/docs/18/ddl-priv.html)
(reviewed 2026-12-24); that upstream fact does not prove this integration works.

**Approval request:** approve only the above two statements on the existing isolated
`pipesentinel_test` database, using the existing table-owner/migrator, after confirming
actual local target, role flags/memberships, owners, revision and effective table/column/
PUBLIC privileges. No approval for development is requested at this checkpoint.
No statement has been executed. Any unexpected target/grant state stops execution.
This would grant reads across global mappings/users, not row-scoped access. It does
not implement tenant isolation or authorize public/shared use. A constrained database
lookup function is a future alternative requiring separate privileged-code review.

For future approved integration execution, supply the existing explicit isolated
test URLs and exact target consent privately. Run only
`tests/integration/test_postgres_identity_resolution.py`, not the old migration runner
unless its broader behavior has separately been authorized. The new fixture verifies
both actual roles, restricted flags, exact current revision, known schema inventory
and empty domain tables. It performs rollback-only synthetic setup under migrator,
with service transactions using savepoints on the same connection. Those cases test
SQL behavior, not runtime populated-row access. The separate runtime test currently
expects all five columns to be unreadable and sanitized failure. After the approved
grants, set `PIPESENTINEL_TEST_IDENTITY_READ_APPROVED=pipesentinel_test` only in that
test process: it requires all five privileges and expects an unknown-account result
from a real runtime SELECT. It installs no grants itself.

A successful populated-row runtime lookup still needs approved committed synthetic
setup/cleanup or another reviewed harness; the prepared migrator cases and runtime
empty lookup must not be misrepresented as that evidence. Old privilege-denial tests
also need reviewed expectations before running a future complete suite after grants;
this slice deliberately leaves those historical tests unchanged. No migration is
required for resolution.

## Remaining risks and acceptance status

- Implemented and unit-verified: exact identity resolution, unknown-account rejection,
  inactive-account rejection, invalid-state denial, immutable result and narrow query.
- Not verified: PostgreSQL execution, current live privileges, runtime successful
  populated-row resolution, full uv dependency validation and lock freshness.
- Unchanged authentication gates: access-token type/human-subject policy, JWKS byte
  bounds/global refresh policy and deployment/proxy log redaction. Resolution cannot
  compensate for a verifier accepting the wrong token class.
- No organization/workspace authorization, RLS, lifecycle mutation, linking, account
  provisioning, organization provisioning or new public route. An internal user ID
  is not an authorization grant. SQLAlchemy errors are suppressed for presentation,
  but raw exception-context introspection/logging must still be handled cautiously
  by any future API integration.

This is ready for owner code review, not operational/security acceptance. Stop before
organization provisioning. Do not amend phase completion claims until missing gates
have actual evidence.

## DO IT YOURSELF and INTERVIEW READY

Owner task: trace one successful request and four failures (unknown, suspended,
broken mapping, unavailable database) through verifier -> resolver -> repository.
Acceptance: identify which layer rejects each, name the exact columns read, explain
why no write occurs, and distinguish executed tests from prepared tests. Submit your
explanation and review comments before requesting the next slice.

Explain in your own words:

1. Why are both issuer and subject needed, and why can equal emails belong to two users?
2. What does the resolver's structural validation prove, and what can it never prove?
3. Why use an outer join when a foreign key already exists? Why reject two results?
4. Why does a fresh transaction matter even for a SELECT? What would happen if this
   service silently committed an existing transaction containing pending writes?
5. Why is an immutable resolved user ID insufficient to authorize a later action?
6. How do column grants differ from row-level authorization? Why is migration-role
   test success insufficient to show runtime success?
7. Which prepared tests need real PostgreSQL, and which current security gaps remain
   even after all unit tests pass?

## Proposed separate conventional Git commits

Run only after owner review; commands are proposals, not executed actions. From the
repository root, stage explicit files to avoid unrelated owner changes. Unit tests
stay with their implementation; integration coverage and review evidence are separate.

```text
git add backend/src/pipesentinel/identity/errors.py backend/src/pipesentinel/identity/repository.py backend/src/pipesentinel/identity/services.py backend/tests/test_identity_resolution.py
git diff --cached --check
git diff --cached
git commit -m "feat(identity): resolve existing accounts from verified principals"

git add backend/tests/integration/test_postgres_identity_resolution.py
git diff --cached --check
git diff --cached
git commit -m "test(identity): prepare PostgreSQL resolution and privilege checks"

git add docs/phase03-03-identity-resolution-review.md
git diff --cached --check
git diff --cached
git commit -m "docs(identity): record resolution evidence and privilege gates"
```

Inspect any pre-existing staged content before committing. The earlier untracked
lifecycle plan is a separate design artifact; review/stage it independently if desired.
No blanket `git add .`, automatic commit or push is authorized.
