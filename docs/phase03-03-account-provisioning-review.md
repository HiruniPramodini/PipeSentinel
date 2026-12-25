# Phase 03.03.2 user account provisioning implementation and verification review

## Completed isolated database verification — 2026-12-25

**CODEX ASSISTED / REVIEW AND VERIFY — local verification passed, awaiting owner
review at Phase 03.03.2.** The owner separately approved the two exact INSERT grants,
committed synthetic setup, runtime provisioning/concurrency tests, scoped migrator
cleanup and guarded empty-test-schema roundtrip exclusively in `pipesentinel_test`.
This supersedes the earlier pending-live-approval record below. No later stage or
production/shared deployment is authorized.

### Verified target and narrowly scoped execution

- Canonical runtime and migration keys were loaded privately from saved root `.env`;
  only the database name was replaced in memory. Both actual logins authenticated
  to **pipesentinel_test** on loopback port **55432**. No development connection
  was opened; process legacy aliases were removed from the test child environment.
- Revision **0001_foundation**, database owner `pipesentinel_admin`, schema/table
  owner `pipesentinel_migrator`, exact ten-table inventory and nine empty domain
  tables passed preflight. Both roles had no elevated cluster attributes or
  memberships. Existing five SELECT column grants were present and no broader
  runtime permissions were found. All four proposed INSERT column privileges were
  false before execution.
- Only the following two additions were committed, in one migrator transaction,
  after repeating actual-target/revision/schema-owner/restricted-role checks:

```sql
GRANT INSERT (display_name)
ON TABLE app.users TO pipesentinel_app;
GRANT INSERT (user_id, issuer, subject)
ON TABLE app.user_identities TO pipesentinel_app;
```

The transaction checked effective privileges before commit. Original SELECT grants
were preserved; no new SELECT, whole-table, UPDATE, DELETE, administrative, PUBLIC,
membership, organization, credential or default privilege was granted.

### Actual command results

Commands ran from `backend` using project Python **3.13.18**. A short-lived Python
parent loaded canonical saved-dotenv values, validated the isolated URLs, pinned both
canonical child settings to `pipesentinel_test`, removed legacy process aliases and
set both `PIPESENTINEL_TEST_IDENTITY_READ_APPROVED` and
`PIPESENTINEL_TEST_PROVISIONING_APPROVED` to exactly `pipesentinel_test`. Credentials
traveled only in child environment memory; none were printed or placed in arguments.

| Check | Actual outcome |
|---|---|
| `.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- tests/integration/test_postgres_account_provisioning.py -vv -p no:cacheprovider --basetemp=.pytest-tmp-phase03-03-2-integration --tb=short` | **11 passed, zero skipped**, **1.04 s** |
| `.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -q -p no:cacheprovider --basetemp=.pytest-tmp-phase03-03-2-full --tb=short` | **241 passed, zero skipped**, one existing warning, **20.50 s** |
| Isolated `test_runtime_read_privilege_contract` rerun through the same guarded runner after string-parenthesization lint fixes | **1 passed**, **1.50 s**; all 14 actual denial statements passed |
| `.venv\Scripts\python.exe -m ruff check src tests migrations scripts` | Passed after correcting four implicit string-concatenation parenthesization findings in new negative test statements |
| `.venv\Scripts\python.exe -m ruff format --check src tests migrations scripts` | Passed; **48 files already formatted** |
| `.venv\Scripts\python.exe -m mypy src migrations scripts` | Passed; **33 source files** |
| Existing uv **0.13.13**: `pip check` | **42 packages checked, all compatible** |
| Existing uv executable: `lock --check --offline` | Passed; **43 packages resolved** |
| Protected-file comparison inside the test parent | Saved root `.env` unchanged during provisioning run; `.env`, dependency manifest and lock unchanged during full-suite run |
| Fresh post-suite test-database inspection | Correct revision/owners; empty domain tables; exactly approved permissions retained; no role or PUBLIC grant expansion |
| Git whitespace, new-file whitespace and updated-document local links | Passed; existing LF/CRLF conversion warnings only |

The complete suite comprises **194 non-integration cases + 47 PostgreSQL cases**
(26 foundation, 10 identity resolution, 11 provisioning). It includes offline
migration/unsafe-target tests, exact three-attempt retry-unit checks and the guarded
database roundtrip. The existing Starlette/HTTPX deprecation warning remains; no
dependency was changed to hide it. Dependency consistency is not a vulnerability scan.
uv ran through its existing per-user Python Scripts executable with required access;
no installation/synchronization was performed.

### Concurrency, transaction and admission evidence

- Eight separate runtime Sessions were synchronized after all observed the same
  identity absent. Exactly **one** response had `created=True`; every response
  identified the same user. Exactly **seven** real PostgreSQL **23505** errors named
  **uq_user_identities_issuer_subject**. The service rolled back each losing attempt
  before resolving the winner. Fresh counts found **one user, one identity and zero
  organization memberships**, including an orphan-user scan in the scenario namespace.
- A competing runtime transaction inserted an identity then deliberately failed while
  another request was attempting insertion. The first transaction rolled back; the
  second succeeded. Final scenario counts again showed one user/identity, no orphan.
  This is a controlled correctness interleaving, not a throughput/lock-latency benchmark.
- Fault injection after the user INSERT and after the identity INSERT produced
  sanitized unavailable errors. Fresh reads saw **zero user/identity rows** after
  rollback; a subsequent call succeeded. Both writes therefore shared the tested
  runtime database transaction.
- Lost-response-style retry returned the same UUID with `created=False`, without
  replacing the committed profile. Existing display name/contact email remained
  unchanged. Distinct external identities were not merged through contact email.
- Empty admission policy created no records. Both suspended and archived fixtures
  rejected runtime provisioning without changing status or creating another user.
  No organization membership was created by provisioning.
- The **three-attempt ceiling** and non-retry of other constraints/schema/table/error
  codes passed unit tests in the full suite. The live eight-way race exercised real
  conflict recovery, not artificial repeated-exhaustion of that ceiling. The commit-
  failure unit case simulates an ambiguous commit outcome; no live network failure
  or Docker interruption was injected.

### Effective runtime permission report after the roundtrip

| Object | Allowed SELECT columns | Allowed INSERT columns |
|---|---|---|
| `app.users` | id, status | display_name |
| `app.user_identities` | issuer, subject, user_id | user_id, issuer, subject |
| Other seven domain tables and `app.alembic_version` | None | None |

For every `app` column, effective INSERT/SELECT matched only those sets; column
UPDATE/REFERENCES were false. Effective whole-table SELECT/INSERT/UPDATE/DELETE/
TRUNCATE/REFERENCES/TRIGGER/MAINTAIN were false. Runtime retained schema USAGE but
no schema CREATE or database CREATE/TEMP. App/migrator roles retained restricted flags
and zero memberships. No PUBLIC table/column ACL entries were present; test migrator
default-ACL entry count was zero. No grants were reapplied by this read-only post-check.

**Actual runtime denials, SQLSTATE 42501:** five sensitive/unrelated SELECTs (user
email, identity ID, organization ID, producer verifier and version row); INSERTs
specifying user status/email/ID, identity ID, and an unrelated organization; user
status UPDATE, identity-user reassignment UPDATE, and DELETE of users/identities.
These **14 statements** supplement catalog checks. Each used its own connection
transaction, automatically rolled back; no administrative permission was used by
the runtime to pass a test.

### Cleanup and migration roundtrip safety

Positive service commands used **pipesentinel_app**. The existing test-only
**pipesentinel_migrator** performed synthetic seeding, inspection and cleanup.
Each scenario had a random synthetic issuer/name namespace. Cleanup derived only
that scenario's user IDs, removed its identity rows, then those users; FK RESTRICT
would stop unexpected references. No TRUNCATE, global cleanup or unrelated deletion
was used. A fresh read after the 11-case run confirmed all **nine domain tables empty**
before the full suite's roundtrip.

The existing migration downgrade independently locks all affected domain tables and
refuses nonempty state before any drop; exact target/consent guards stayed intact.
Its approved test-only downgrade/upgrade passed. Since recreation closes ACLs, the
test restored only the previously approved two SELECT grants plus the two approved
INSERT grants. Final fresh connections confirmed **0001_foundation**, **ten expected
migrator-owned tables**, **nine empty domain tables**, and the exact permission matrix
above. No database was deleted/recreated, no development migration ran and no
Docker container or volume operation occurred.

### Changed files, limits and next boundary

No provisioning implementation fix was needed after live execution. This verification
added explicit negative INSERT/reassignment/DELETE statements to
`test_postgres_identity_resolution.py` and updated comments in `test_postgres.py`;
Ruff's concatenation-parenthesization findings were corrected without changing the
SQL text. This report, development status and ADR 0009's test-grant status were updated.
Existing owner changes were preserved. No commit or push was performed.

The default-deny admission decision remains proposed for owner design review; approval
to exercise grants/tests does not silently enable production admissions or a public
route. Exact-pair admission depends on trusted server composition and verified human
identity. Column INSERT privileges cannot prevent arbitrary compromised SQL from
linking a new identity to an existing user. Access-token-type validation, human-subject
policy, JWKS size/global refresh, deployment log redaction, audit/quotas, general
authorization, tenant context and RLS remain open security gates. RLS is enabled on
zero tables; this is not tenant isolation, public-readiness or production verification.

**DO IT YOURSELF / INTERVIEW READY:** explain why seven unique conflicts do not leave
seven orphan users; distinguish actual live race/rollback results from simulated
bounded-retry/commit-failure unit evidence; name all five SELECT and four INSERT
columns, and explain why these are not row authorization. Owner review is next.
**Stop at Phase 03.03.2; no organization provisioning or later phase is authorized.**

### Separate conventional commit proposals for the verified state

Inspect already-staged files and the full diff first. The earlier accepted resolution
baseline is still uncommitted/untracked here; the commands intentionally include its
resolver unit tests and referenced design/review documents so the resulting commits
retain the tested cases and local links. Record that baseline separately first if
preferred. No commands below have executed.

```text
git add backend/src/pipesentinel/identity/errors.py backend/src/pipesentinel/identity/repository.py backend/src/pipesentinel/identity/services.py backend/src/pipesentinel/identity/validation.py backend/src/pipesentinel/identity/provisioning_policy.py backend/tests/test_account_provisioning.py backend/tests/test_identity_resolution.py
git diff --cached --check
git diff --cached
git commit -m "feat(identity): add policy-gated atomic account provisioning"

git add backend/tests/integration/test_postgres_account_provisioning.py backend/tests/integration/test_postgres.py backend/tests/integration/test_postgres_identity_resolution.py
git diff --cached --check
git diff --cached
git commit -m "test(identity): verify provisioning races rollback and scoped privileges"

git add docs/adr/0009-account-provisioning-admission.md docs/phase03-03-account-provisioning-review.md docs/development-status.md docs/phase03-03-lifecycle-plan.md docs/phase03-03-identity-resolution-review.md
git diff --cached --check
git diff --cached
git commit -m "docs(identity): record phase 03.03.2 database verification"
```

Historical implementation/approval records below are retained as chronology and are
superseded by the current executed evidence above.

## Historical implementation-only review

**CODEX ASSISTED — implementation and offline verification complete for owner review,
2026-12-25. Live provisioning verification awaits separate approval.**

## Authorization and baseline

**Accepted decision:** the owner accepted Phase 03.03.1's 187 passing tests,
36 PostgreSQL cases, zero skips and successful quality/dependency checks. That is
historical accepted evidence, not a new full-suite run for this slice. The owner
explicitly authorized this practical implementation; the older AGENTS.md boundary
is superseded only for this named scope. See [owner policy](../AGENTS.md),
[lifecycle plan](phase03-03-lifecycle-plan.md) and
[accepted baseline report](phase03-03-identity-resolution-review.md).

**Implemented scope:** explicit admission, user/identity creation, idempotent retry,
whole-transaction unique-conflict recovery, inactive-account denial, sanitized errors
and prepared tests. No endpoint, organization/membership grant, identity linking,
account-status mutation, RBAC, migration or extra dependency was added. Root `.env`
and existing credentials were preserved.

## Eligibility and authorization requirements

**LEARN FIRST:** a verified token proves an external identity under the verifier's
contract. Permission to create an application account is a separate decision.
`ProvisioningPolicy` is an immutable, server-owned exact issuer/subject allowlist.
Default/omitted policy denies before querying the database. Admission is checked on
every invocation, including an existing-account retry, without revealing account
state to an identity denied this command. General account resolution remains separate.

This slice does not enable a policy anywhere: there are no configured production
admissions, API route or client toggle. A trusted future caller must approve each
identity against the configured provider's human-subject contract and supply a policy
from trusted server composition. Never derive admission from request fields, email,
caller-supplied internal IDs, issuer trust alone or arbitrary token roles. Changing
admission requires replacing the server policy; this is not account suspension.

This manual rule intentionally narrows the lifecycle plan's unaccepted provider-wide
self-registration assumption. See [proposed ADR 0009](adr/0009-account-provisioning-admission.md)
for concepts, alternatives, benefits, limitations and the owner decision. It is
implemented deny-by-default for review, not represented as an accepted onboarding
or general authorization design.

## Service behavior and transaction design

1. Structurally validate `VerifiedPrincipal` using the unchanged exact-identity
   rules. This does not verify a raw token; the existing verifier must do that first.
2. Require an explicit server-owned policy and exact-pair admission. No database
   access on a policy denial.
3. Validate display name: strict string, at most 150 characters before trimming,
   nonblank after trimming, reject Unicode control/format/surrogate/private/unassigned
   categories. Strip only profile whitespace, never issuer/subject. No email input.
4. Require a fresh, transactional SQLAlchemy Session with no pending caller work.
   The accepted engine/session factory must use real database transactions, not
   DBAPI autocommit. Services own transaction begin/commit/rollback; repositories
   own only explicit SQL. No network/provider call occurs inside a transaction.
5. Look up the exact issuer/subject pair. Return existing active user UUID with
   `created=False` after transaction exit; never overwrite profile/email/status.
   Suspended/archived accounts raise `AccountUnavailable`; broken mappings deny.
6. For absence, INSERT user display name only and RETURNING its UUID; defaults supply
   active status, UUID and timestamps. Then INSERT identity user_id/issuer/subject.
   Do not request identity.id back: Core `.inline()` suppresses implicit PK RETURNING,
   preserving its no-SELECT boundary. Email starts NULL. No membership is created.
7. Return frozen `ProvisionedAccount(user_id, created=True)` only after transaction
   exit succeeds. A failure after either write rolls back both.
8. Retry only SQLSTATE **23505** with constraint **uq_user_identities_issuer_subject**,
   schema **app**, table **user_identities**. The context first rolls back the entire
   losing user-plus-identity transaction; a new transaction looks up the winner.
   Maximum three attempts. Other integrity/database errors are sanitized unavailable
   failures, not arbitrary duplicate retries. No locale-sensitive error-text parsing.

The issuer/subject pair is the retry identity, not the display name. Different names
in concurrent requests use the first committed profile; later calls never update it.
A lost response after commit is recovered by another admitted call returning the same
UUID. A connection failure at commit has an ambiguous outcome: report unavailable,
then let a caller retry safely. No exactly-once-delivery claim is made.

**Duplicate guarantee:** one mapped user for each external identity. Distinct external
identities may create distinct users even if they represent the same person; proving
they are the same person requires the separately gated linking workflow. No email
merge, reassignment, upsert or lookup by profile attributes is implemented.

## Changed files and responsibilities

| File | Change and purpose |
|---|---|
| [validation.py](../backend/src/pipesentinel/identity/validation.py) | Shared structural validation moved from the resolver without changing its accepted identity rules. |
| [provisioning_policy.py](../backend/src/pipesentinel/identity/provisioning_policy.py) | Immutable exact-pair admission, default denial, rejection of mutable configuration. |
| [errors.py](../backend/src/pipesentinel/identity/errors.py) | Fixed safe codes for provisioning denial, invalid profile and unavailable provisioning; authentication errors stay separate. |
| [repository.py](../backend/src/pipesentinel/identity/repository.py) | Minimal Core INSERT statements; user UUID RETURNING only; no identity PK RETURNING, update or commit. |
| [services.py](../backend/src/pipesentinel/identity/services.py) | Explicit provisioning, shared account-state/fresh-session checks, atomic transaction and bounded precise-conflict retry. Existing resolution remains read-only. |
| [test_account_provisioning.py](../backend/tests/test_account_provisioning.py) | 43 new unit cases covering policy, input, existing/inactive/broken mapping, rollback/retry, error diagnostics, commit failure and privilege-sensitive SQL construction. |
| [test_postgres_account_provisioning.py](../backend/tests/integration/test_postgres_account_provisioning.py) | 11 prepared runtime PostgreSQL cases, including eight simultaneous sessions and a rolling-back competitor; explicit approval gate; no DDL/grants. |
| [test_postgres.py](../backend/tests/integration/test_postgres.py) | Prepare restoration of only the proposed INSERT column grants after the existing empty-table roundtrip, gated separately from read-only approval. Missing read gate stops before downgrade. No new grant executed. |
| [test_postgres_identity_resolution.py](../backend/tests/integration/test_postgres_identity_resolution.py) | Keep original denial matrix unless write approval is explicitly set; then expect only four INSERT columns and retain actual denial of status INSERT/UPDATE/DELETE and sensitive reads. |
| [ADR 0009](adr/0009-account-provisioning-admission.md), this report, [development status](development-status.md) | Admission decision for review, actual evidence, live approval packet and explicit remaining gates. |

Models, migration history, API/dependencies, request schemas, `.env.example`, runtime
configuration, dependency manifest and lock were not changed by this slice. Existing
unrelated owner edits were present at entry and preserved. No commit or push occurred.

## REVIEW AND VERIFY: actual executed evidence

Commands from `backend`, using the existing Python 3.13 backend environment:

| Check | Actual result |
|---|---|
| `.venv\Scripts\python.exe -m pytest tests/test_account_provisioning.py tests/test_identity_resolution.py -q -p no:cacheprovider --tb=short` | **80 passed**: 43 new provisioning + 37 resolver cases |
| `.venv\Scripts\python.exe -m pytest -q -m 'not integration' -p no:cacheprovider --basetemp=.pytest-tmp-phase03-03-2-unit --tb=short` | **194 passed, 47 deselected**, one existing Starlette/HTTPX warning, **8.90 seconds** |
| `.venv\Scripts\python.exe -m pytest tests/integration/test_postgres_account_provisioning.py --collect-only -q -p no:cacheprovider` | **11 cases collected**; no fixture/database execution |
| Full `pytest --collect-only` | **241 cases collected**; not a full-suite execution |
| `.venv\Scripts\python.exe -m ruff check src tests migrations scripts` | Passed after correcting the new import order |
| `.venv\Scripts\python.exe -m ruff format --check src tests migrations scripts` | Passed; **48 files already formatted** |
| `.venv\Scripts\python.exe -m mypy src migrations scripts` | Passed; **33 source files**. Initial Core-table typing errors were corrected with concrete Table casts; tests are outside this mypy command. |
| Existing installed uv: `pip check` | **42 packages compatible** |
| Existing installed uv: `lock --check --offline` | Passed; **43 packages resolved**, no dependency/lock changes |
| Read-only canonical runtime privilege review on `pipesentinel_test` | Existing five SELECT privileges preserved. INSERT(display_name) on users and INSERT(user_id/issuer/subject) on identities were all **false**. No writes/grants were executed. |
| Git whitespace, new/untracked file whitespace and local document links | Passed; existing LF/CRLF conversion warnings only |

Unit sessions use real SQLAlchemy transaction contexts with mocked persistence; they
verify control flow and clean transaction boundaries, not PostgreSQL durability or
locking. A compiled SQL check does not prove runtime privilege behavior. The new
database cases remain **prepared, not executed** until the owner separately approves
new grants and committed synthetic test changes. No new migration/DDL, database
INSERT/UPDATE/DELETE, grant or migration roundtrip ran during this slice. The accepted
36-case baseline is preserved as historical evidence, not claimed rerun here.

No passing full database-inclusive suite is claimed for Phase 03.03.2. The existing
deprecation warning remains. Dependency consistency is not a vulnerability scan.
Whitespace and local document links passed; no broken local targets were found.

## PostgreSQL acceptance tests prepared for separate approval

The module refuses to enable its fixture unless
`PIPESENTINEL_TEST_PROVISIONING_APPROVED=pipesentinel_test`. Approval must be real,
not inferred from setting a flag. It then requires explicit isolated test URLs,
existing exact test consent, matching endpoints/port, actual database/roles,
restricted flags, expected revision/schema/inventory, empty domain tables and the
required INSERT privileges. It executes **no DDL or grants** itself.

After approval, positive services run as **pipesentinel_app**, not the migrator.
The migrator supplies committed synthetic fixtures, counts/inspection and cleanup
restricted to each random scenario namespace/known synthetic IDs. Cleanup deletes
only scenario identities then their users, never TRUNCATE or broad deletion; foreign
key RESTRICT stops unexpected references. Runtime receives no DELETE or UPDATE.
Do not run these cases concurrently with a migration roundtrip or another suite.

Prepared cases:

- Successful commit contains user plus identity, active/default state, NULL email,
  no organization membership.
- Empty admission policy leaves no records.
- Lost-response retry returns same ID without profile overwrite.
- Existing mapping preserves display name and contact email.
- Suspended and archived identities remain unchanged (two cases).
- Failure after user insertion and after identity insertion leaves no records;
  subsequent fresh call succeeds (two cases).
- Eight separate runtime sessions first observe absence using a bounded barrier;
  exactly one wins, seven receive the exact unique conflict then resolve its user;
  post-commit inspection finds one user/identity and no orphan users.
- A transaction that inserted the competing identity rolls back while the other
  request is attempting insertion; the waiting request succeeds without an orphan.
- An existing contact email never selects/merges a different external identity.

The full suite's existing permission matrix was extended conditionally for the exact
proposed INSERT columns. Without the new approval marker, its earlier read-only
expectations remain intact. The existing disposable roundtrip has prepared restoration
of those two INSERT grants only after approval and recreation; no whole-table grant,
extra column or default privilege is permitted.

## Exact live approval request — not executed

**No schema migration or new dependency is required.** Existing defaults, UUIDs,
foreign key and identity uniqueness suffice. Current runtime INSERTs are closed.
Proposed additions, only in the existing isolated **pipesentinel_test**:

```sql
GRANT INSERT (display_name)
ON TABLE app.users TO pipesentinel_app;

GRANT INSERT (user_id, issuer, subject)
ON TABLE app.user_identities TO pipesentinel_app;
```

Existing SELECT(id,status) on users and SELECT(issuer,subject,user_id) on identities
remain sufficient. No SELECT(display_name/email/identity.id), explicit ID/status/email
INSERT, UPDATE, DELETE, sequence, membership, organization, CREATE, PUBLIC, role or
default-privilege grant is proposed. The user UUID RETURNING uses existing SELECT(id).
This is why identity insertion suppresses implicit RETURNING rather than requesting
another sensitive-column grant.

**Separate approval requested:** the two exact INSERT column grants on
`pipesentinel_test`, and execution of the reviewed synthetic provisioning/rollback/
concurrency tests with committed setup and narrowly scoped migrator cleanup there.
For a complete-suite run, include the existing guarded empty-test-table migration
roundtrip with restoration only of the already approved SELECT grants plus these
INSERT grants after recreation. Reconfirm target/login/revision/ownership/roles/
empty data and effective permissions first; stop on unexpected state. No development
database connection/change or Docker/credential operation is included.

After that approval, pin canonical child settings privately to the test target,
set both exact-target identity-read and provisioning approval markers, run the new
module, then all integration cases/full suite sequentially. Verify actual runtime
inserts, negative sensitive-column/status/ownership writes, unrelated tables,
post-cleanup zero rows and exact ACLs before marking the slice database-verified.
Do not silently skip its new cases and claim acceptance.

## Security risks and evidence limits

- A valid bearer token alone never admits this command, but the application relies
  on trusted verification and a trusted caller. `VerifiedPrincipal`/policy objects
  are constructible Python values, not externally verifiable capabilities.
- Manual exact-pair admission must review the provider's human/service-account
  subject contract. Access-token-type validation remains an authentication gap;
  an allowlist cannot fix accepting the wrong token class for the same identity.
- Admission policy replacement/revocation is a server-composition responsibility;
  this slice provides no hot reload, entitlement store, audit or session revocation.
- Current INSERT permission denial remains intact. If approved, narrow INSERT grants
  still allow arbitrary SQL to associate an identity with an existing user. The
  service never does that, but column privileges do not enforce its policy or row
  ownership against compromised runtime SQL. No shared/public exposure is authorized.
- JWKS response-size/global refresh policy, deployment log redaction, audit, quotas,
  RBAC/tenant context/RLS and operational security remain unresolved. No tenant
  isolation or production-readiness claim.
- Read-at-lookup active state can later change; future mutations must recheck state
  in their reviewed transaction. No suspension/owner protocol is implemented here.
- Retry is bounded and exact-constraint-specific; unknown/deadlock/serialization/
  connection failures return unavailable rather than retrying arbitrary operations.
  Actual race/durability/runtime INSERT behavior remains unverified until live tests.

## Technical learning and owner review tasks

**LEARN FIRST:** a transaction is an atomic unit of database work; a unique constraint
arbitrates requests across processes. SELECT-then-INSERT alone cannot prevent a race.
A failed PostgreSQL statement invalidates its transaction, so querying a winner inside
that failed transaction is incorrect. A savepoint that rolls back only the identity
could leave an orphan user; this service instead rolls back the entire attempt.
SQLAlchemy contexts implement the boundary, while PostgreSQL tests must establish
its actual behavior. Alternatives include serializable transactions or keyed advisory
locks; they add retry/locking obligations and are not needed by this chosen design.

**DO IT YOURSELF:** review the admission rule and diagram two sessions that both see
no identity. Explain where each user is inserted, which constraint rejects the loser,
where rollback happens, and why only one user survives. Then explain a commit whose
response is lost, and a retry that finds a suspended winner. Acceptance: name the
four proposed INSERT columns, the existing five SELECT columns and every live action
still requiring approval. Submit your explanation and approve/revise the ADR before
the next implementation stage. Full implementation was explicitly authorized here;
no later practical slice is implied.

**INTERVIEW READY:**

1. Why do signature verification, provisioning admission and organization permission
   answer different questions?
2. Why does an exact issuer/subject allowlist need operator/provider review? Why is
   email unsafe as an identity key even when verified?
3. Why does three-attempt retry inspect SQLSTATE and the exact schema/table/constraint,
   rather than every IntegrityError or database error string?
4. Why must retry start a new transaction? What does READ COMMITTED change about
   seeing the winning row? How is a rolling-back winner different?
5. Why suppress identity INSERT's implicit RETURNING? Which permission would it
   otherwise need? Why is no sequence grant needed for these UUID defaults?
6. Why do changing display names or a lost HTTP response not create another account?
7. Why do unit doubles and 194 passing offline tests not establish concurrency or
   atomicity against actual PostgreSQL/runtime privileges?
8. What could a compromised runtime do with the proposed column grants, and what
   row-level/privileged-operation alternatives need review before shared deployment?

## Separate proposed conventional commits

Inspect existing staged content and each diff. Earlier accepted resolution work is
still uncommitted/untracked in this workspace; committing the listed source files
would include that baseline too unless the owner records it separately first. Do
not assume a Phase 03.03.1 commit already exists. No command below was executed.

```text
git add backend/src/pipesentinel/identity/errors.py backend/src/pipesentinel/identity/repository.py backend/src/pipesentinel/identity/services.py backend/src/pipesentinel/identity/validation.py backend/src/pipesentinel/identity/provisioning_policy.py backend/tests/test_account_provisioning.py
git diff --cached --check
git diff --cached
git commit -m "feat(identity): add policy-gated atomic account provisioning"

git add backend/tests/integration/test_postgres_account_provisioning.py backend/tests/integration/test_postgres.py backend/tests/integration/test_postgres_identity_resolution.py
git diff --cached --check
git diff --cached
git commit -m "test(identity): prepare provisioning races and scoped insert checks"

git add docs/adr/0009-account-provisioning-admission.md docs/phase03-03-account-provisioning-review.md docs/development-status.md
git diff --cached --check
git diff --cached
git commit -m "docs(identity): record provisioning admission and verification gates"
```

Do not stage unrelated owner edits or credentials. Do not commit this as a passing
live-provisioning release until the separate execution gate has actual evidence.
Stop at Phase 03.03.2 for owner review.

## Official references reviewed 2026-12-25

These describe upstream concepts, not proof of PipeSentinel integration:

- [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html): default denial and explicit permission checks.
- [OIDC Core section 5.7](https://openid.net/specs/openid-connect-core-1_0.html#ClaimStability): stable issuer/subject identity rather than mutable profile claims.
- [SQLAlchemy 2.1 transactions](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html): service transaction contexts and rollback behavior.
- [PostgreSQL 18 transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html): concurrent visibility and unique-conflict behavior.
- [PostgreSQL 18 SQLSTATE codes](https://www.postgresql.org/docs/18/errcodes-appendix.html): structured 23505 uniqueness classification.
- [SQLAlchemy 2.1 INSERT inline mode](https://docs.sqlalchemy.org/en/21/core/dml.html#sqlalchemy.sql.expression.Insert.inline): suppress implicit RETURNING.
- [PostgreSQL 18 INSERT](https://www.postgresql.org/docs/18/sql-insert.html): column-specific INSERT and RETURNING SELECT requirements.
