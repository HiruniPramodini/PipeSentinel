# Phase 03.03 final verification and owner acceptance review

**CODEX ASSISTED — REVIEW AND VERIFY, 2026-12-27. Formally owner accepted within
the reviewed implementation scope.** Scope is the owner-approved internal identity,
account and organization provisioning slice, including its isolated database proof.
No Phase 03.04 implementation, commit or push occurred. The [03.04 plan](phase03-04-organization-action-policy-plan.md)
is ready for owner review; it does not authorize implementation.

## Formal scoped owner acceptance

**Accepted decision — project owner, 2026-12-27:** “I accept Phase 03.03 within its
reviewed implementation scope.” Basis: preserved-cluster PostgreSQL endpoint recovery,
78 passing PostgreSQL tests, 353 passing full-suite tests, zero skips and successful
static/dependency verification. This acceptance covers exact identity resolution,
default-deny internal account/organization provisioning, atomic initial ownership,
durable receipts, constrained actor locking and their reviewed isolated verification.

It does not accept the whole Phase 03, production authentication/authorization,
tenant isolation, public/shared deployment or unimplemented workflows. All residual
security gates and lifecycle deferrals below remain. The owner-led 03.04 matrix is
next; no implementation before owner matrix approval and authorized practical work.
Historical failures and the test-only correction remain part of the evidence.

## Recovery and preservation evidence

The owner corrected all five private endpoint settings. Structural checks confirmed
the four URLs use postgresql+psycopg, their intended app/migrator role, a present
password, host 127.0.0.1, explicit port 15432, database pipesentinel and no query
overrides. Values were not printed. The agent did not edit `.env`.

Immediately before the [approved controlled recreation](postgres-host-port-migration.md),
both Windows exclusion tables excluded 55432 but not 15432; an exclusive loopback
15432 bind succeeded. Checks verified the exact existing container/image/volume,
PG_VERSION, PGDATA, cluster identifier, network, resource limits and credential
environment. No development/test client connections were present. Read-only
administrative inventory used the postgres maintenance database, not development.

Executed only the reviewed project/service-scoped Compose command:

```text
docker compose --env-file .env -p pipesentinel-dev -f infra/docker/compose.yaml -f infra/docker/compose.port-migration.yaml up -d --no-deps --no-build --pull never --force-recreate --timeout 60 --wait --wait-timeout 90 postgres
```

The actual executable was the existing per-user DockerDesktop docker.exe. No image
pull/build, volume allocation/removal, network replacement, initialization, exclusion
change, credential reset, database creation or restoration occurred.

| Preservation check | Verified result |
|---|---|
| Replacement container | pipesentinel-dev-postgres-1, fa1751ba4686355d8ddfb2b04cba3ced2ee723d499585cdd394929025c1236fa |
| Container state | Healthy |
| Active publication | 127.0.0.1:15432 -> 5432/tcp |
| Windows listener and TCP | Listener on 127.0.0.1:15432; connection succeeds |
| Same image | sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328 |
| Same named volume/mount | pipesentinel-dev_postgres_data -> /var/lib/postgresql, read/write |
| Same PGDATA / major | /var/lib/postgresql/18/docker / 18 |
| Same cluster identifier | 7719116644299812907 |
| Same network | Existing pipesentinel-dev_default network ID unchanged |
| Database and role inventories | Complete selected catalog inventories equal before/after recreation, including OIDs, ownership/encoding and role flags; no password verifiers selected |
| Credential configuration | POSTGRES_DB/USER/PASSWORD and PGDATA equal before/after; values withheld |
| Saved configuration | `.env` unchanged during execution; owner edits preceded the execution baseline |

The shared server was briefly interrupted by the explicitly approved recreation.
No application SQL connection, migration or data mutation targeted the development
database. Normal PostgreSQL shutdown/recovery is not a database rollback/restore claim.
Reusing a volume is not a tested backup or disaster-recovery guarantee.

## Exact isolated target and approved operations

**Verified actual target:** 127.0.0.1:15432 / pipesentinel_test, PostgreSQL
**18.7 (Debian 18.7-1.pgdg13+5)**. Both restricted canonical logins authenticated:
pipesentinel_migrator and pipesentinel_app. URLs were derived privately from saved
canonical settings by changing only database name in memory, validated before
connection, and pinned into child-process canonical/test settings. Legacy process
aliases were removed. Credentials never appeared in arguments, reports or output.

Read-only preflight passed: database owner pipesentinel_admin; app schema/tables
owned by pipesentinel_migrator; no elevated flags including replication/BYPASSRLS;
no role memberships; revision 0001_foundation; exact ten-table inventory; nine empty
domain tables; original five SELECT/four INSERT columns; no UPDATE/whole-table/PUBLIC/
default grants; no app functions/RLS; no runtime schema/database CREATE or TEMP.

All three reviewed SHA-256 values matched before execution and after verification:

| Artifact | SHA-256 |
|---|---|
| migrations/versions/0002_org_provisioning.py | `1E63C46EDF72A96A746F0ED7C01CDE9ECA1A38835F8ABFD98CF8B54998D609EE` |
| migrations/proposals/0002_org_provisioning.sql | `4042DB130FB10CFA65E998DF30651CEA41754B970A7B1EBF428ABFD40C7EFE0D` |
| migrations/proposals/0002_org_provisioning_grants.sql | `8C830C6C080B9A95AE8B414254E93FA3D9B0F4D485C62942E62813417AD5BA84` |

Ran `.venv\Scripts\python.exe -m alembic upgrade 0002_org_provisioning` only with the
test-pinned migration setting and exact schema/organization approval markers. It
created the receipt table and fixed lock function, with runtime/PUBLIC closed.
Verified function source/owner/properties/owner-only initial EXECUTE and schema
alignment before executing the exact seven-statement grant transaction. No runtime
user UPDATE permission was added. Frozen 0001 and its SQL artifact were not rewritten.

Final state: **0002_org_provisioning**, **11 migrator-owned tables**, **ten empty domain
tables**, expected receipt defaults, eight explicitly named constraints, seven NOT
NULL constraints, three RESTRICT FKs and three implicit unique indexes. Fresh
post-suite `alembic check` reports no metadata difference.

## Exact effective runtime permissions

| Table | SELECT columns | INSERT columns |
|---|---|---|
| users | id, status | display_name |
| user_identities | user_id, issuer, subject | user_id, issuer, subject |
| organizations | id, status | name, slug |
| organization_memberships | id, organization_id, user_id, role, status | organization_id, user_id, role |
| organization_provisioning_requests | creator_user_id, request_key, name, slug, organization_id | creator_user_id, request_key, name, slug, organization_id |
| Other domain tables and Alembic version | None | None |

Total **17 SELECT columns / 14 INSERT columns / zero UPDATE columns**, plus EXECUTE
on only app.lock_provisioning_actor(uuid) among app functions. No whole-table
SELECT/INSERT/UPDATE/DELETE/TRUNCATE/REFERENCES/TRIGGER/MAINTAIN permissions, column
REFERENCES, runtime schema/database CREATE/TEMP, unexpected memberships/defaults or
PUBLIC table/column grants. Function ACL contains only owner and intended runtime
EXECUTE entries, neither with grant option. Ownership retains inherent authority.

Actual SQL denials supplement effective catalog checks: email/contact and other
ungranted reads, status/explicit-ID inserts, identity reassignment, user display-name/
status changes on either seeded actor, membership role change, direct user-row FOR
UPDATE, function alteration, schema CREATE and DELETE. Unauthorized permission
statements return **42501**. Runtime service commands use runtime credentials;
synthetic setup/inspection/scoped cleanup use only the test migrator.

## Live behavioral and lock-security evidence

- Identity resolution and account provisioning retain exact issuer/subject semantics,
  no email-based linking, active-user checks, atomic user/identity writes and bounded
  exact-constraint retry. All prior resolver/account PostgreSQL cases ran at the head.
- Organization creation commits one organization, one active initial owner for the
  resolved actor, and one durable receipt. Extra ownership inputs/default-deny policy
  and constructed invalid requests deny. No default workspace/grant is created.
- Identical actor/key/payload retry returns original IDs; changed name/slug conflicts;
  distinct actors may reuse keys; slug reuse under another key conflicts. Eight
  simultaneous same-actor sessions converge to one org/owner/receipt. Distinct actors
  competing for a slug have one winner. No exactly-once delivery claim follows.
- Faults after each of the three writes roll back all organization ownership state;
  fresh reads see no partial effects and retry succeeds. Scoped cleanup leaves all
  ten domain tables empty. RESTRICT prevents parent deletion and rows survive denial.
- Function is owned by the restricted migrator, SECURITY DEFINER, VOLATILE, STRICT,
  PARALLEL UNSAFE, with fixed pg_catalog,pg_temp search path and qualified app.users/
  pg_catalog.text references. Its exact fixed SELECT has no dynamic SQL/mutation.
  Caller search-path changes do not alter the result; only id/status return, NULL/
  unknown IDs yield no rows, and caller role remains runtime afterward.
- Ordinary status UPDATE blocks behind the actor row lock. Commit, rollback and
  close release it; a one-connection pool reuses the same backend and permits the
  later status writer. A creator observed blocked behind suspension rejects after
  suspension commits. Already suspended/archived users cannot create organizations.
- Guarded empty-only downgrade visits 0001 (function absent), then base; upgrade
  verifies frozen foundation closed permissions before head recreation/restoration.
  Only four prior and seven reviewed grant statements are restored. No populated
  or development downgrade, runtime cleanup grant, CASCADE or global cleanup ran.

## Commands, results and corrected verification mistakes

All pytest invocations used the guarded `scripts/run_postgres_tests.py --database
pipesentinel_test --allow-schema-changes pipesentinel_test -- ...` from backend,
with all four exact-target approval markers in the private child environment.
Python **3.13.18** ran the suite. Pytest cache/bytecode writes were disabled; basetemp
paths were under Windows TEMP. Counts and times are observations, not benchmarks.

| Check | Actual outcome |
|---|---|
| Initial organization module, `-vv -x -p no:cacheprovider --tb=short` | **30 passed, 1 failed**, 3.91 s; wrong deletion SQLSTATE expectation, explained below |
| Corrected organization module, `-q -x -p no:cacheprovider --basetemp=.../pipesentinel-org-live-corrected --tb=short` | **31 passed**, zero skips, 5.08 s |
| All integration cases, `-m integration -q -x -p no:cacheprovider --basetemp=.../pipesentinel-all-postgres-15432 --tb=short` | **78 passed, 275 deselected**, zero skips, one existing warning, 7.00 s |
| Complete regression, `-q -x -p no:cacheprovider --basetemp=.../pipesentinel-phase03-final-full --tb=short` | **353 passed**, zero failures/skips, one existing warning, 10.93 s |
| Ruff check src/tests/migrations/scripts | Passed |
| Ruff format --check same paths | Passed; 58 files already formatted |
| Mypy src/migrations/scripts, TEMP cache | Passed; 38 source files |
| Existing uv pip check | 42 packages checked, all compatible |
| Existing uv lock --check --offline | Passed; 43 packages resolved, no rewrite |
| Fresh post-run target/head/owners/ACL/function/emptiness checks after each database run | Passed |
| Fresh final Alembic metadata comparison after full-suite roundtrip | Passed |
| `.env`/manifest/lock protected comparisons in execution parents | Unchanged during migration/grants/test runs |
| Updated documentation file targets/whitespace, required evidence/plan files and git diff --check | Passed; existing LF/CRLF notices only |

Two verification mistakes were corrected without changing approved schema/grants:

1. The ad-hoc catalog check initially compared all pg_constraint rows with eight
   explicit model constraints. PostgreSQL 18 also records seven expected NOT NULL
   entries. Read-only inspection established exact correspondence; the audit then
   checked both groups separately before grants. See [catalog documentation](https://www.postgresql.org/docs/18/catalog-pg-constraint.html),
   reviewed 2026-12-27. No structural/security mismatch or new migration was found.
2. The deletion test expected 23503, but RESTRICT correctly returned **23001**.
   The test now requires that exact code, app schema, the receipt membership FK for
   membership deletion, and intact parent rows. This is a test-only correction, not
   permission weakening. [PostgreSQL error codes](https://www.postgresql.org/docs/18/errcodes-appendix.html)
   distinguish restrict_violation from foreign_key_violation; reviewed 2026-12-27.

The existing Starlette/HTTPX deprecation warning remains. No dependency install,
synchronization or upgrade was performed. Compatibility checks are not a security scan.

## Accepted scope, residual limits and owner checklist

**Accepted owner decisions:** explicit workspace grants for every human, including
owners/admins; HTTP adapters deferred to 03.08; successful linking/global status
management deferred to separately authorized v0.7 lifecycle work. Proof/one-use
intent/operator authority/audit/owner-continuity requirements remain mandatory before
those workflows. Current inactive-state checks are implemented and tested, not deferred.

Residual gates remain visible:

- 03.02 access-token typing/human-subject policy, actual JWKS byte/key bounds/global
  refresh policy, and deployment/proxy/tracing redaction are unresolved. No real
  provider deployment or lifecycle mutation route was enabled.
- Function EXECUTE can lock any known user UUID. The service derives/checks actor,
  but arbitrary runtime SQL can cause contention. Idle transaction/resource limits
  and future RLS/narrow global lookup need separate review. Migrator ownership is
  more capable than a hypothetical dedicated function owner and can bypass future
  owner-sensitive RLS; re-review explicitly at 03.07.
- Column INSERT grants do not enforce row ownership against a compromised runtime.
  Direct SQL can bypass service admission/atomicity. RBAC, RLS, audit and quotas remain
  future security work; the current result is local-only verification, not isolation.
- Last-owner mutation/suspension/transfer protocol, secure linking, global lifecycle
  authority and retention/recovery are not implemented. Receipts have indefinite
  retention and are deduplication state, not an audit trail.
- Lost-response retry is exercised as repeat invocation; no live network/ambiguous-
  commit fault, sustained load/deadlock campaign, multi-process refresh, backup/restore
  or production deployment guarantee is claimed.

**REVIEW AND VERIFY acceptance checklist:**

- [x] Port recovery preserves exact initialized storage/image/cluster/credentials.
- [x] Exact isolated target and reviewed migration/grant hashes verified.
- [x] Schema, runtime/function ACLs and no user UPDATE verified live.
- [x] All 78 PostgreSQL cases and full 353-case suite pass with zero skips.
- [x] Concurrency, inactive actors, rollback, idempotency, denial and pool release pass.
- [x] Guarded empty-only migration roundtrip/restoration and fresh metadata checks pass.
- [x] Quality/dependency checks pass; failure history and warning retained.
- [x] Owner workspace and lifecycle decisions recorded without weakening later gates.
- [x] Owner reviewed and formally accepted this scoped Phase 03.03 evidence on 2026-12-27, preserving residual gates.
- [ ] Owner approves the 03.04 authorization matrix before any independent implementation task begins.

**DO IT YOURSELF / INTERVIEW READY:** explain why a valid UUID or EXECUTE privilege
is not row authorization; why 23001 proves a restriction rather than a missing parent;
why seven catalog NOT NULL entries were expected; what remains after each write fault;
and why 353 passes do not establish tenant isolation. The implementation is owner accepted
within this scope; Phase 03 completion and shared/public deployment remain unaccepted.

## Changed files and conventional commit commands

Execution required only a test assertion correction in
test_postgres_organization_provisioning.py, plus evidence/status/ADR updates and the
new 03.04 plan. The earlier endpoint, migration, function, fixture and verification changes have since been recorded in Git history. The latest remaining changes are the formal acceptance/scope documents and matrix exercise; see the current commit plan. Unrelated files were preserved.

No staging/commit/push ran. Use the [current responsibility-based commit plan](phase03-03-commit-plan.md),
which accounts for the latest history, all remaining documentation changes, explicit file lists and private-file exclusions. It supersedes
earlier historical staging recipes. Do not stage `.env`, generated data, `tatus`,
or the unrelated README-named file.

## Git privacy verification for formal acceptance

Read-only checks in the acceptance-recording session confirmed root `.gitignore`
patterns ignore `.env` and `.env.*` (with `.env.example` explicitly allowed), and
`git ls-files` contains no private `.env`. `git check-ignore -v` also confirms
backend/.env and .env.local are ignored. The Git index was empty of staged changes.
A private exact-value check found none of the current saved database credential
values in the current index or relevant versionable working files; only a PASS/FAIL
result was printed. No credentials were copied into this document or tool arguments.
This verifies the current reviewed tree/index, not every historical credential or
an exhaustive secret scan of all Git history. Preserve the ignore rules and explicit
staging lists; ignored files can still be force-added, which is not authorized.

No database operation or test rerun was needed to record owner acceptance. Earlier
executed commands/results above remain the actual evidence; documentation file-target,
status-label, commit-coverage and whitespace checks are recorded for this update.

**Formal-record validation:** documentation file targets, the matrix-exercise anchor,
acceptance status/date and whitespace checks pass. The four explicit staging groups
cover exactly all **23 remaining documentation files** against reviewed HEAD ff442d3;
the index remains unstaged. Current private credential/index checks pass. These are
documentation/Git checks, not new test or database results. Codex made no commit or push.
