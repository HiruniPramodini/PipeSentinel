# Phase 03.03 activation preparation and security review

**Completed verification supersedes historical gates below, 2026-12-27:** owner-approved 15432 recovery and isolated migration/grants succeeded. All 78 PostgreSQL cases and 353 full-suite tests pass; the owner formally accepted the reviewed scope on 2026-12-27. See [final evidence and recorded scoped acceptance](phase03-03-acceptance-review.md). The earlier preparation/failure narrative is preserved; 03.04 implementation remains unauthorized.

**Current supersession notice, 2026-12-27:** the owner has resolved the workspace-grant and lifecycle-deferral decisions. Windows excludes 55432; a reviewed [host-port migration procedure](postgres-host-port-migration.md) prepares 15432 on the exact existing volume. Old target/decision statements below are historical. Recreation and the revised exact endpoint still await approval; prior artifact hashes remain unchanged.

**CODEX ASSISTED — LEARN FIRST / REVIEW AND VERIFY, 2026-12-27. Prepared for owner
review only.** No live database connection, migration, grant, database test, Docker
operation, development-data change, credential/configuration change, commit or push
was performed. No Phase 03.04 implementation was started.

## Proposed locking decision

Recommend the fixed actor-row lock capability in [proposed ADR 0011](adr/0011-constrained-provisioning-lock.md).
The repository now calls `app.lock_provisioning_actor(uuid)` instead of issuing direct
locking SELECT. The prepared migration creates the function, immediately closes its
default EXECUTE ACL, and the proposed grant script grants runtime EXECUTE. The
function returns id/status and locks exactly the requested existing user row; it
cannot change user values. This is a reviewable proposal, not an accepted new ADR.

The old `UPDATE(display_name)` grant is removed from the proposal. With no row-level
policy, it would permit modifying **every user's display_name**, including other
users, using unrestricted SQL predicates or no WHERE at all. It is required for the
old direct row-locking SELECT but is unnecessary with the constrained capability.

| Mechanism | Least privilege / unauthorized changes | Correctness and operations |
|---|---|---|
| Direct FOR UPDATE plus column UPDATE | Authorizes real name updates across all users | Simple; row lock coordinates ordinary status SQL; released with transaction; pooled connections require transaction cleanup |
| Transaction-scoped advisory lock | Avoids user UPDATE; caller can contend on arbitrary lock keys | Transaction release is pool-compatible, but only cooperating writers participate. A raw status UPDATE can race. Needs shared key namespace, UUID mapping/collision policy and lock order across every lifecycle writer |
| Fixed SECURITY DEFINER function, proposed | Runtime gets lock capability and existing id/status projection, no user UPDATE | Retains physical row-lock coordination, rollback and transaction release. Requires privileged-source/owner/path/ACL review and future RLS reassessment |
| Shared/key-share row lock | Still needs UPDATE permission for locking SELECT | Does not provide the required exclusive creator serialization |
| Separate lock table or serializable isolation | Adds schema/capabilities or retries | Does not independently solve coordination with ordinary status writers while preserving this requirement |

Keep transactions short and use consistent user-before-organization lock order for
future multi-object writers. Deadlock/timeouts must roll back safely; no automatic
retry of arbitrary database errors is introduced. Current provisioning still retries
only the exact receipt uniqueness conflict, at most three attempts. Existing service
transaction boundaries, admission policy, actor revalidation and receipt semantics
are unchanged.

Function safeguards: one SQL statement, UUID parameter, qualified `app.users`, fixed
`pg_catalog, pg_temp` search path, explicit cast, STRICT/VOLATILE/PARALLEL UNSAFE,
restricted migrator ownership, no dynamic SQL, mutation or transaction control.
PUBLIC/runtime EXECUTE revocation happens within creation's Alembic transaction.
Runtime cannot replace/alter it or create app-schema objects. Positive function
execution does not authorize the actor; the service still enforces admission.

**Residual risk:** runtime can lock any known user UUID, so it retains denial-of-service
potential. Timeouts on normal clients do not prevent a compromised connection from
holding an idle transaction. Runtime INSERT grants also remain broader than row
authorization. The function owner owns users and may bypass future RLS; 03.07 must
explicitly reassess this path. This is the recommended boundary within this slice,
not proof of production readiness or tenant isolation.

Official references reviewed **2026-12-27**:
[SELECT privileges](https://www.postgresql.org/docs/18/sql-select.html),
[row/advisory locking](https://www.postgresql.org/docs/18/explicit-locking.html),
[safe definer functions](https://www.postgresql.org/docs/18/sql-createfunction.html).
Upstream documentation explains mechanisms; live tests must establish our behavior.

## Verified original artifacts and prepared replacement

Before editing, all three original SHA-256 values matched the baseline audit:

| Original artifact | Verified SHA-256 |
|---|---|
| proposals/0002_org_provisioning.py | `ED25BF72C86D4F03D269549F70C7D1257F1B36861B7D19B4363609DCC33783F0` |
| proposals/0002_org_provisioning.sql | `05ABC6BDC374DD335DD9A9921985F05D3FC863AE8B5D4024D1079F289006B811` |
| proposals/0002_org_provisioning_grants.sql | `A73B10B428167778F06E9538FF8B892457C462C81EAD8CA465DE0052FF00694D` |

The prepared revision moved into `versions`; it is now the single discoverable head
`0002_org_provisioning`, parent `0001_foundation`. Discoverability is not evidence of
application. Existing exact-test approval/schema-owner/role guards remain. The
original receipt table operations/constraints remain; the added function and its
revocation are the only additional upgrade operations. Downgrade still refuses
offline/nonempty receipt removal and drops the function only after the receipt
emptiness/lock check, without CASCADE. Frozen 0001 is unchanged.

Current approval artifacts (SHA-256 of prepared on-disk bytes):

| Prepared artifact | SHA-256 |
|---|---|
| [versions/0002_org_provisioning.py](../backend/migrations/versions/0002_org_provisioning.py) | `1E63C46EDF72A96A746F0ED7C01CDE9ECA1A38835F8ABFD98CF8B54998D609EE` |
| [proposals/0002_org_provisioning.sql](../backend/migrations/proposals/0002_org_provisioning.sql) | `4042DB130FB10CFA65E998DF30651CEA41754B970A7B1EBF428ABFD40C7EFE0D` |
| [proposals/0002_org_provisioning_grants.sql](../backend/migrations/proposals/0002_org_provisioning_grants.sql) | `8C830C6C080B9A95AE8B414254E93FA3D9B0F4D485C62942E62813417AD5BA84` |

Line-ending normalization can change byte hashes. Recompute and re-review any
changed bytes before execution; do not reuse these hashes for altered artifacts.
The offline SQL is a review artifact, not a replacement for Alembic version tracking.

## Review of every proposed grant

The prior five SELECT/four INSERT column capabilities remain. Seven statements are
proposed, with the first replacing the old UPDATE grant:

| New capability | Justification and remaining limitation |
|---|---|
| EXECUTE app.lock_provisioning_actor(uuid) | Lock/recheck actor without runtime user UPDATE; callable for any known UUID |
| organizations SELECT(id,status) | Minimal RETURNING/replay state; global projection remains readable through direct SQL |
| organizations INSERT(name,slug) | Uses database ID/status defaults; direct SQL can create an organization without a service transaction |
| organization_memberships SELECT(id,organization_id,user_id,role,status) | Minimal returned membership and replay validation |
| organization_memberships INSERT(organization_id,user_id,role) | Initial owner creation; SQL capability is not restricted to service-derived actors or literal owner |
| organization_provisioning_requests SELECT(creator_user_id,request_key,name,slug,organization_id) | Durable actor-key lookup and payload comparison; service supplies actor scope |
| organization_provisioning_requests INSERT(same five columns) | Immutable completed receipt; FKs bind membership, not active-owner role |

Expected resulting matrix: **17 SELECT columns, 14 INSERT columns, zero UPDATE
columns, one specific function EXECUTE**. No whole-table grant, DELETE, generated-ID
INSERT, email/contact read, receipt ID/time read, CREATE, elevated flag, role membership
or default-privilege change. Unexpected existing UPDATE permission must stop preflight;
this patch does not silently revoke or repair live permissions.

## Fixture alignment and prepared security evidence

All enabled PostgreSQL modules now require exact schema/identity/account/organization
approval markers and the already-applied prepared head. Baseline fixture startup no
longer runs `upgrade head`. Shared read-only preflight validates exact
`pipesentinel_test:55432`, actual logins, database/schema/table owners, restricted
flags including replication/BYPASSRLS, memberships, exact 11-table inventory, closed
test defaults/PUBLIC ACLs, function inventory/body/properties/ACL, and effective runtime
permissions. Existing empty-domain checks remain. No startup grant repair is added.

The shared head matrix is used by resolution and organization permission tests.
Statements now deliberately authorized (organization ID SELECT and name/slug INSERT)
are replaced with denied contact-email SELECT/status INSERT, retaining meaningful
negative coverage. User-name UPDATE is explicitly denied. Older foundation coverage
remains through frozen offline 0001 rendering and an explicit 0001 roundtrip checkpoint.

The separately gated roundtrip checks all domain tables empty before any downgrade,
visits 0001 and verifies the function is absent, visits base, recreates frozen 0001
and checks closed permissions, then upgrades head. It restores only four prior grant
statements plus the seven reviewed additions. It does not grant runtime cleanup
authority. Run alone with no concurrent writers. Migration guards still independently
refuse nonempty destructive operations; a failed intermediate step must be inspected
rather than retried with broader privileges.

Prepared organization PostgreSQL cases now include:

- Existing atomic owner/receipt creation, default denial, inactive actors, identical
  replay, payload/key conflicts, actor-key separation, eight-session convergence,
  cross-actor slug races and rollback after each of three writes.
- Exact function owner, fixed body/path/properties and EXECUTE ACL; projection-only
  result, NULL/unknown UUID behavior and caller-role restoration despite caller path.
- Actual SQL denials for user-name/status updates on both seeded users, direct
  FOR UPDATE, function alteration and app-schema CREATE; unchanged stored users.
- Status writer blocked by the actor lock, release after commit/rollback/close and
  physical one-connection pool reuse; a creator observed blocked behind a status
  writer must reject after suspension commits.
- Receipt actor-key/organization uniqueness, creator/organization/membership FKs,
  name/slug checks and RESTRICT parent deletion with rollback-only extra fixtures.

These are prepared tests, not live results. Synthetic principals do not verify real
provider identity or token type. No live commit-ambiguity/network interruption or
deadlock-injection experiment is claimed. Migrator fixture cleanup remains limited
to randomized synthetic namespaces/IDs with FK RESTRICT; do not run concurrently
with other suites or maintenance.

## Exact documentation conflicts and proposed resolution

| Document | Exact conflicting statement |
|---|---|
| [Security model](security-model.md), incremental identity | “all humans, including owners/admins, need explicit workspace operator/viewer grants for pipeline and incident data access” |
| [ADR 0008](adr/0008-organization-saas-model.md), accepted direction | “explicit workspace operator/viewer grants for pipeline and incident data access, including owners and administrators” |
| [Architecture](system-architecture.md), organization SaaS boundary | “Owners/admins have organization-wide access subject to lifecycle/action rules; admins cannot manage owners.” |
| [Database design](database-design.md), workspace memberships | “Owners/admins have organization-wide access subject to lifecycle and action rules.” |
| Database design, section 12 matrix | “View monitoring results” gives Owner/Admin “Yes”, Operator/Viewer “Scoped”; “Manage pipelines” similarly gives Owner/Admin “Yes” |

**Recommendation pending owner confirmation:** organization roles authorize only
reviewed organization-management actions; all human pipeline/incident access requires
an explicit workspace grant. Rewrite broad owner/admin wording and annotate matrix
cells with the workspace requirement after confirmation. Explicitly decide grant
administration/self-grant rules. A blanket owner/admin bypass would defeat sibling-
workspace isolation; this patch implements no such bypass. Source documents received
review notices, not a silently accepted new action matrix.

Lifecycle scope also conflicts: the [lifecycle plan](phase03-03-lifecycle-plan.md)
lists “Secure linking”, “Account lifecycle” and API contracts including proposed
`POST /api/v1/accounts/me`, `GET /api/v1/accounts/me` and `POST /api/v1/organizations`.
It explicitly says “If successful end-to-end linking is required to close 03.03,
the phase remains open until that additional design/scope is approved”. Current code
has internal resolver/provisioning services and state denial, with none of those
routes, successful linking, operator status mutation or owner-continuity commands.

**Recommendation pending owner confirmation:** accept the internal-service/database
slice separately; place HTTP adapters under explicitly authorized 03.08 work and
record linking/status/recovery as deferred or separately scoped requirements. If
those remain mandatory for 03.03, leave 03.03 open. Denial or an unmounted route does
not establish a successful feature. No scope reduction is accepted by this report.

AGENTS.md now records today's preparation authorization and separate live/later-phase
gate. Development status and ADR 0010 point to this checkpoint; historical report
hashes/counts/grants remain labelled history. Relocated migration links were repaired.

## Dependency investigation and offline results

**Verified observation:** the restricted execution view could not resolve uv via
PATH, Python module lookup, or the documented absolute executable path. Running that
same existing absolute executable through approved elevated access succeeded:
`uv 0.13.13 (f213d1e48 2026-12-04 x86_64-pc-windows-msvc)`. Thus restricted visibility/
execution explains the earlier launch failure; no missing-installation claim or
reinstallation is justified.

From `backend`, existing executable
`C:/Users/hirun/AppData/Local/Programs/Python/Python313/Scripts/uv.exe`:

- `pip check`: **42 packages checked, all compatible**.
- `lock --check --offline`: **43 packages resolved**, passed.

No dependency install, synchronization, update or lock rewrite occurred. Compatibility
checks are not a vulnerability scan. The existing Starlette/HTTPX warning remains.
The SQL renderer initially failed because an ad-hoc invocation lacked `src` on its
import path; adding that path in memory allowed offline rendering. Initial offline
verification then found stale SQL and a missing function-drop test mock; both were
corrected. Final executed checks:

| Command from backend, using existing `.venv/Scripts/python.exe` | Result |
|---|---|
| `-m pytest -q -m 'not integration' -p no:cacheprovider --basetemp="$env:TEMP\pipesentinel-activation-reviewed" --tb=short`, process-local `PYTHONDONTWRITEBYTECODE=1` | **275 passed, 78 deselected**, one existing warning, 18.05 s |
| `-m pytest --collect-only -q -p no:cacheprovider` | **353 collected**, 0.85 s; not live execution |
| `-m ruff check --no-cache src tests migrations scripts` | Passed after import ordering and one explicit dict-literal correction |
| `-m ruff format --check --no-cache src tests migrations scripts` | Passed; 58 files formatted |
| `-m mypy --cache-dir "$env:TEMP\pipesentinel-activation-mypy" src migrations scripts` | Passed; 38 source files |
| `git diff --check`, new-file whitespace and local documentation file targets | Passed; existing Git LF/CRLF notices only |
| Frozen 0001, dependency manifest and lock Git comparison | Unchanged |

The initial unit attempt had 2 failures/266 passes while the SQL artifact and downgrade
mock were being corrected. An intermediate complete offline rerun passed 268 tests;
the final 275-test result above includes the added activation safety cases. None of
the 78 database cases has run in this preparation session.

## Exact isolated execution plan — NOT authorized yet

1. Review this complete patch and ADR 0011. Accept/revise locking and lifecycle scope.
   Recheck current hashes, `git diff`, frozen 0001 and unchanged dependency artifacts.
2. Approve only existing loopback port **55432 / pipesentinel_test**; expected database
   owner **pipesentinel_admin**, schema/table/function owner **pipesentinel_migrator**,
   runtime **pipesentinel_app**. No development target, new database, role/credential,
   Docker or default-ACL change is included.
3. A short-lived private parent loads canonical settings, replaces only database name
   in memory, pins both child canonical URLs to test, removes legacy overrides, and
   validates matching loopback/55432/no-query-override URLs before either connection.
   Never print URLs/passwords or include them in process arguments.
4. Read-only preflight on both actual logins: exact target, restricted flags and zero
   memberships, owners, exactly `0001_foundation`, nine empty domain tables plus
   Alembic, original five SELECT/four INSERT columns, no UPDATE/broad/default/PUBLIC
   grants and no unexpected functions/objects. Stop on any mismatch or denied access;
   do not repair settings/credentials/ACLs to make the run pass.
5. Only after this explicit owner execution approval, the private child sets all four
   exact-target markers: `PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES`,
   `PIPESENTINEL_TEST_IDENTITY_READ_APPROVED`,
   `PIPESENTINEL_TEST_PROVISIONING_APPROVED`,
   `PIPESENTINEL_TEST_ORGANIZATION_PROVISIONING_APPROVED`, each `pipesentinel_test`.
   From `backend`, run `.venv\Scripts\python.exe -m alembic upgrade 0002_org_provisioning`
   with the canonical migration setting pinned to test. Do not run the offline SQL
   directly. Verify revision, 11-table inventory, function source/owner/closed ACL,
   defaults/constraints/indexes and metadata compatibility before granting execution.
6. As the verified migrator, execute only the reviewed
   `migrations/proposals/0002_org_provisioning_grants.sql` transaction. Inspect its
   guards and effective 17/14/0 column plus one-function matrix before acceptance.
   Confirm no PUBLIC execution and no permission to modify/replace the function.
7. Run the prepared organization module alone through the guarded runner below;
   require all cases executed, no skips. Verify committed synthetic rows/rollback
   counts and narrow cleanup through fresh connections. Stop on any failure.
8. Confirm ten empty domain tables, then run all integration cases, then full suite
   sequentially. Approve committed synthetic setup/cleanup and empty-only roundtrip
   explicitly; never parallelize that roundtrip with another test process.
9. Fresh post-suite inspection repeats head/owners/metadata/empty-domain/function/ACL/
   role/default checks. Rerun Ruff/mypy/uv/lock/whitespace and record actual counts,
   warnings, commands and limitations. Present owner acceptance evidence; stop.

Future commands from `backend`, only inside that approved private test environment:

```text
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- tests/integration/test_postgres_organization_provisioning.py -q -p no:cacheprovider --tb=short
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -m integration -q -p no:cacheprovider --tb=short
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -q -p no:cacheprovider --tb=short
```

The runner supplies test URLs/schema consent, not the other three approvals. It does
not activate migrations/grants at startup. The explicit roundtrip test does execute
gated DDL and restoration SQL. On failure, inspect actual revision/transactions/ACLs;
never presume rollback or automatically downgrade nonempty state. Forward correction
or extra cleanup requires reviewed scope. No development upgrade is implied.

## Owner checklist and next boundary

**DO IT YOURSELF / INTERVIEW READY:** explain how ordinary SQL suspension interacts
with each lock option; which rows the old UPDATE grant could modify; and why the
new function still carries an availability risk. Walk through new creation, same-key
replay, suspended retry, failure after owner INSERT and connection-close rollback.

- [ ] Accept/revise proposed ADR 0011, including definer ownership/path/EXECUTE and RLS caveat.
- [ ] Review exact prepared hashes and all seven grants; confirm no runtime user UPDATE.
- [ ] Confirm workspace-access policy; authorize reconciliation rather than assuming it.
- [ ] Accept explicit 03.03 scope/deferrals, or keep the wider lifecycle phase open.
- [ ] Review head fixtures, unchanged 0001, new security cases and scoped cleanup.
- [ ] Approve/reject only the exact isolated target and named migration/grant artifacts.
- [ ] Separately include synthetic committed writes, cleanup, concurrency and empty-only roundtrip in execution approval.
- [ ] Require successful real PostgreSQL results and owner review before accepting verification.

03.02 access-token typing/human-subject policy, actual JWKS byte/key bounds and global
refresh policy, and deployment/proxy/tracing redaction remain unresolved. No mutation
route is enabled. Shared/public exposure, general authorization/RLS/audit and Phase 04
readiness remain blocked. No later phase or commit is authorized by approval of this
preparation report alone.

## Changed files and separate commit commands

Prepared migration/SQL/grant artifacts and repository call implement the proposed
capability. Migration/unit tests verify offline head/frozen foundation and guards.
Four PostgreSQL modules plus the new shared contract and approval-safety tests align
head/ACLs/roundtrip and prepare security behavior. ADR 0011 records the consequential
proposal; AGENTS/status/roadmap/design notices and historical report links distinguish
preparation from execution and flag unresolved policy/scope.

No staging or commits ran. After explicit commit authorization, inspect each staged
diff and keep unrelated `tatus` and the unrelated README-named file unstaged:

```text
git add backend/migrations/proposals/0002_org_provisioning.py backend/migrations/versions/0002_org_provisioning.py backend/migrations/proposals/0002_org_provisioning.sql backend/migrations/proposals/0002_org_provisioning_grants.sql backend/src/pipesentinel/identity/organization_repository.py backend/tests/test_migrations.py backend/tests/test_organization_migration_proposal.py backend/tests/test_organization_provisioning.py docs/adr/0010-organization-provisioning-receipts.md docs/adr/0011-constrained-provisioning-lock.md
git diff --cached --check
git diff --cached
git commit -m "feat(identity): prepare constrained provisioning actor locks"

git add backend/tests/integration/_organization_contract.py backend/tests/integration/test_postgres.py backend/tests/integration/test_postgres_identity_resolution.py backend/tests/integration/test_postgres_account_provisioning.py backend/tests/integration/test_postgres_organization_provisioning.py backend/tests/test_organization_activation_safety.py
git diff --cached --check
git diff --cached
git commit -m "test(db): align guarded organization provisioning head fixtures"

git add AGENTS.md docs/development-status.md docs/roadmap.md docs/database-design.md docs/system-architecture.md docs/phase03-03-organization-provisioning-review.md docs/phase03-baseline-audit-2026-12-27.md docs/phase03-03-activation-preparation-review.md
git diff --cached --check
git diff --cached
git commit -m "docs: record activation preparation and security approval gates"
```

These commands describe commit grouping, not permission to commit or push.
