# Phase 03.03 final security review and blocked database verification

**Completed verification supersedes historical gates below, 2026-12-27:** owner-approved 15432 recovery and isolated migration/grants succeeded. All 78 PostgreSQL cases and 353 full-suite tests pass; the owner formally accepted the reviewed scope on 2026-12-27. See [final evidence and recorded scoped acceptance](phase03-03-acceptance-review.md). The earlier preparation/failure narrative is preserved; 03.04 implementation remains unauthorized.

**Current supersession notice, 2026-12-27:** the owner has resolved the workspace-grant and lifecycle-deferral decisions. Windows excludes 55432; a reviewed [host-port migration procedure](postgres-host-port-migration.md) prepares 15432 on the exact existing volume. Old target/decision statements below are historical. Recreation and the revised exact endpoint still await approval; prior artifact hashes remain unchanged.

**CODEX ASSISTED — REVIEW AND VERIFY, 2026-12-27. Database gate blocked; Phase
03.03 is not accepted or complete.** The owner conditionally accepted the constrained
actor-lock architectural direction and authorized only the reviewed isolated
migration/grants/tests, conditional on matching hashes and successful safety checks.
Those conditions were not all met: the test endpoint is unreachable. No live
migration, grant, database test, development connection, Docker operation, credential
or environment-file edit, commit or push occurred. No Phase 03.04 work started.

## Exact artifact review

### Resumed verification — 2026-12-27, 14:09 UTC

Resumed directly at the existing hash/preflight gate under the renewed conditional
authorization; no activation preparation or implementation was repeated. All three
reviewed hashes still match. Elevated read-only SQL preflight again failed with
OperationalError, SQLSTATE unavailable. A separate elevated TCP check again returned
ConnectionRefusedError **10061** for `127.0.0.1:55432`. No actual database identity,
owner, ACL or revision could be established; no migration, grant or database test ran.

Fresh requested checks on the unchanged implementation:

- `pytest -q -m 'not integration' -p no:cacheprovider
  --basetemp="$env:TEMP\pipesentinel-final-verification-resume" --tb=short`:
  **275 passed, 78 deselected, one existing warning, 14.72 s**.
- Ruff lint passed; format check passed, **58 files**; mypy passed, **38 source files**.
- Existing uv `pip check`: **42 compatible packages**; offline lock check passed,
  **43 packages resolved**. No installation or dependency change.

The **78 PostgreSQL cases and complete database-inclusive regression remain unrun**.
The conditional request to prepare a 03.04 implementation plan **after successful
verification** has not reached its prerequisite; no such plan or implementation was
started. Workspace-access and lifecycle-scope decisions below remain pending owner
approval. The next step is availability of the existing approved isolated endpoint,
followed by the full read-only preflight, with no assumed live state or automatic
Docker/credential/configuration repair. Only this report and development status were
updated in the resumed attempt; the existing separate commit commands remain applicable.

**Verified observations:** all prepared artifact hashes still match the reviewed
[activation report](phase03-03-activation-preparation-review.md):

| Artifact | SHA-256, verified before connection attempts |
|---|---|
| [Revision](../backend/migrations/versions/0002_org_provisioning.py) | `1E63C46EDF72A96A746F0ED7C01CDE9ECA1A38835F8ABFD98CF8B54998D609EE` |
| [Review SQL](../backend/migrations/proposals/0002_org_provisioning.sql) | `4042DB130FB10CFA65E998DF30651CEA41754B970A7B1EBF428ABFD40C7EFE0D` |
| [Grant script](../backend/migrations/proposals/0002_org_provisioning_grants.sql) | `8C830C6C080B9A95AE8B414254E93FA3D9B0F4D485C62942E62813417AD5BA84` |

The migration, grants, repository, service, ADR 0011 and database fixture contract
were inspected again. No implementation/test/migration/grant artifact changed during
this verification attempt. Frozen 0001, dependency manifest and lock have no Git diff.

## Final security review: source evidence versus live evidence

| Requirement | Verified source/offline observation | Remaining live limitation |
|---|---|---|
| No unnecessary user UPDATE | The old UPDATE(display_name) grant is absent from the prepared grant script. Repository calls a fixed function instead | Current effective database UPDATE privileges could not be inspected |
| Privileged owner | Function is created by the guarded restricted migrator; runtime is not owner. Migration checks actual database/user, schema ownership and elevated role flags | Actual owner/flags/memberships unverified today. Migrator owns other tables and is more capable than a hypothetical dedicated lock-only owner; least privilege is relative to the reviewed existing-role design |
| PUBLIC execution | Migration revokes all function privileges from PUBLIC and runtime in the same creation transaction | Actual function ACL/default privileges could not be inspected |
| Intended runtime execution | Script grants EXECUTE only on the exact UUID signature to pipesentinel_app. Function owner retains its inherent authority; “only runtime” does not exclude the owner or privileged administrators | Effective EXECUTE, inherited access and no grant option require live catalog checks |
| Safe path/references | Fixed `search_path = pg_catalog, pg_temp`; qualified app.users and pg_catalog.text cast; fixed UUID input | Prepared live tests inspect source/properties and exercise a changed caller search path; unrun |
| No unsafe dynamic SQL | One fixed SELECT with a parameter; no dynamic execution, data mutation, transaction control or caller-controlled identifier | No live execution claimed |
| Arbitrary actor IDs | Normal service derives actor from exact verified issuer/subject, checks active status and independent admission, then locks/rechecks that same actor. Function only returns id/status | Direct runtime SQL can lock any known user UUID. This documented availability capability is not row authorization; no claim it is harmless |
| RLS implications | ADR 0011 explicitly warns that migrator ownership can bypass future owner-sensitive RLS and requires 03.07 reassessment | No tenant-isolation/RLS claim; current live RLS state uninspected |
| Lock release | SQL function operates within caller transaction; service owns transaction context | Commit, rollback, close and physical pool-reuse tests are prepared but have not run |
| Inactive actors | Service rejects suspended/archived users before creation and rechecks status after lock. Offline regressions pass | Real PostgreSQL blocking-status/recheck and inactive-account tests remain unrun |

**LEARN FIRST:** a function EXECUTE grant is a capability, not proof that its caller
owns the supplied UUID. Removing user UPDATE eliminates an unnecessary modification
capability, but does not prevent a compromised runtime from holding another user's
row lock. Reviewed statement/pool/test lock timeouts bound normal calls; they do not
solve malicious idle transactions. No network endpoint exposes this function, and
no mutation route or admission policy is enabled by this verification attempt.

Other remaining limits: runtime account/org/membership INSERT grants cannot enforce
service-derived ownership against arbitrary SQL; manual admission policies are
snapshots; linking/status authority and concurrent last-owner continuity are not
implemented; receipts retain canonical input indefinitely; quotas/audit/retention,
narrow global lookup and recovery remain gated. Synthetic principals in tests are
not real-provider authentication evidence. No new claim about production readiness
or absence of all vulnerabilities is made.

## Intended isolated target and failed safety gate

**Intended target, not live-verified:** existing loopback PostgreSQL port **55432**,
database **pipesentinel_test**, migrator **pipesentinel_migrator**, runtime
**pipesentinel_app**, expected database owner **pipesentinel_admin** and
schema/table/function owner **pipesentinel_migrator**. Development is excluded.

A private in-memory Python parent read only the saved canonical runtime/migration
settings, replaced only the database name with pipesentinel_test, validated matching
loopback endpoints/port/roles/no query overrides, and rechecked artifact hashes.
Credentials were not printed, put in process arguments, or saved in a new file.
The planned preflight used read-only transactions and had no DDL/grant path.

| Attempt | Actual result |
|---|---|
| Restricted read-only SQL preflight using existing project Python | OperationalError connecting; database details withheld; no migration/grant path invoked |
| Same read-only SQL preflight with approved elevated access | OperationalError; SQLSTATE unavailable (`None`); no migration/grants |
| Elevated TCP connection to 127.0.0.1:55432, 3-second timeout | ConnectionRefusedError, errno/winerror **10061** |

Connection refusal is not proof of a missing PostgreSQL/Docker installation, invalid
password, or incorrect grants. No Docker/container state was inspected or changed.
No target identity, revision, table contents, actual ACL or live owner was verified.
Therefore conditional execution authorization did not become executable permission
in this attempt. The script never reached migrations, grants or synthetic writes.

Still required before any future execution: successful actual logins; exact database/
server identity and PostgreSQL 18 baseline; expected owners; restricted flags and no
memberships; 0001_foundation; ten owned tables/nine empty domain tables; original five
SELECT/four INSERT columns, zero UPDATE/whole-table/PUBLIC/default grants; no unexpected
functions or RLS; no runtime schema/database CREATE/TEMP. A mismatch must stop rather
than trigger automatic repairs. Those are expectations, not observed live results.

## Fresh verification results

Commands ran from backend with existing `.venv/Scripts/python.exe`, process-local
`PYTHONDONTWRITEBYTECODE=1` for pytest, pytest/Ruff caches disabled, and test/mypy
temporary output under Windows TEMP.

| Check | Actual outcome |
|---|---|
| `-m pytest -q -m 'not integration' -p no:cacheprovider --basetemp="$env:TEMP\pipesentinel-final-security-20261227" --tb=short` | **275 passed, 78 deselected, one existing Starlette/HTTPX deprecation warning**, 6.31 s |
| `-m pytest --collect-only -q -p no:cacheprovider` | **353 collected**, 0.81 s; no database fixture execution |
| `-m ruff check --no-cache src tests migrations scripts` | Passed |
| `-m ruff format --check --no-cache src tests migrations scripts` | Passed; 58 files already formatted |
| `-m mypy --cache-dir "$env:TEMP\pipesentinel-final-security-mypy" src migrations scripts` | Passed; 38 source files |
| Existing uv executable, elevated `pip check` | **42 packages checked, all compatible** |
| Same uv, `lock --check --offline` | Passed; **43 packages resolved** |
| `git diff --exit-code -- backend/pyproject.toml backend/uv.lock backend/migrations/versions/0001_foundation.py` | Passed; unchanged |
| All 78 PostgreSQL tests | **Not executed**, not passed and not represented as runtime skips |
| Database-inclusive complete 353-case regression after live verification | **Not executed**, prerequisite live verification blocked |

No executed pytest failures or skips in the offline selection; the explicit
78-case deselection excludes database tests. Two connection preflights failed before
test execution. Package consistency/offline lock checks are not vulnerability scans.
No dependencies were installed, upgraded or synchronized to hide the existing warning.

## Architecture decisions still awaiting explicit owner approval

### Workspace access

Exact source conflict:

- Security model: “all humans, including owners/admins, need explicit workspace
  operator/viewer grants for pipeline and incident data access”.
- ADR 0008: “explicit workspace operator/viewer grants for pipeline and incident
  data access, including owners and administrators”.
- System architecture: “Owners/admins have organization-wide access subject to
  lifecycle/action rules; admins cannot manage owners.”
- Database design: “Owners/admins have organization-wide access subject to lifecycle
  and action rules.” Its section 12 gives Owner/Admin “Yes” for “View monitoring
  results” and “Manage pipelines”, while workspace roles are “Scoped”.

**Recommendation, not accepted:** organization roles govern reviewed organization
management; every human needs explicit workspace grants for pipeline/incident access.
Clarify self-grant administration and annotate the matrix accordingly. This follows
the more restrictive recorded security direction without implementing a bypass.

**Alternative requiring explicit architecture approval:** give owners/admins inherited
organization-wide data access, then revise security/ADR/action tests and communicate
that workspace grants do not isolate those roles. A separate audited break-glass
mechanism is another future design, with its own authority/expiry/audit requirements.
No alternative was accepted or implemented in this attempt.

### Lifecycle scope

The lifecycle plan includes “Secure linking”, “Account lifecycle” and account/self/
organization HTTP contracts. It states: “If successful end-to-end linking is required
to close 03.03, the phase remains open until that additional design/scope is approved”.
Current services provide resolution, account provisioning, organization provisioning
and inactive-state denial. Successful linking, operator status mutation, last-owner
commands and proposed account/organization HTTP routes are absent.

**Recommendation, not accepted:** accept the internal-service/database slice only
after live verification, authorize HTTP adapters separately in 03.08, and explicitly
defer or separately scope linking/status/recovery. **Alternative:** retain all lifecycle
plan features as 03.03 requirements and leave the phase open until independent
implementation, proof/authority design, migration approvals and tests are complete.
An unavailable route is a protective boundary, not a completed successful feature.

## Acceptance checklist and readiness

- [x] Exact reviewed artifact hashes match.
- [x] Source review finds no unnecessary runtime user UPDATE grant or dynamic SQL.
- [x] Conditional owner preference for ADR 0011 is recorded distinctly from live verification.
- [x] Fresh offline tests, lint, format, types, dependency consistency and lock checks pass.
- [ ] Existing isolated endpoint reachable and actual target/owners/revision/ACLs conclusively verified.
- [ ] Reviewed migration and seven grants applied only after matching preflight.
- [ ] Schema/metadata/constraint/function/privilege evidence verified live.
- [ ] All **78 PostgreSQL cases pass**, zero skips, including locks, inactive users, receipts, races and roundtrip.
- [ ] Full regression suite passes after database verification; fresh post-suite empty-domain/ACL checks pass.
- [ ] Owner decides workspace-access conflict and lifecycle completion scope.
- [ ] Owner accepts actual evidence and residual limits; separately authorizes 03.04.

**Readiness assessment:** not ready for Phase 03.03 final acceptance or Phase 03.04
implementation. Existing offline work is reviewable; the live evidence and architecture
decisions remain missing. 03.02 access-token typing/human-subject policy, JWKS size/key/
global refresh bounds and actual deployment log redaction are still unresolved and
remain prerequisites for their respective mutation/shared-exposure gates.

**DO IT YOURSELF / INTERVIEW READY:** explain why a matching file hash does not prove
the target safe; which statements the definer function can execute; why arbitrary
actor locks remain an availability concern; what an inactive-user race test must
observe; and which currently missing features prevent your chosen 03.03 scope from
closing. Decide the two architecture questions explicitly.

## Resume plan and conventional commits

The owner must make the intended existing isolated service reachable within the
preserved-infrastructure boundary. No credential/configuration changes are suggested
or required by this evidence. Resume with the complete read-only preflight, never
from the migration/grant step. Reconfirm hashes, target, security assumptions and
empty state; stop again on mismatch. Use the exact private-child environment,
migration command, seven-grant script, organization tests, all integration tests,
full suite and final catalog checks in the [reviewed execution plan](phase03-03-activation-preparation-review.md#exact-isolated-execution-plan--not-authorized-yet).
This attempt does not require reapproval of already authorized unchanged scope, but
changes to artifacts, target or security assumptions require owner review first.

**Changed in this attempt:** this evidence report, ADR 0011's conditional status,
and development status. Earlier preparation edits and unrelated untracked files
remain preserved. No source or test fixes were made to manufacture a passing gate.

No commits ran. After explicit commit authorization, inspect staged content and use
the separate implementation/fixture/documentation groups in the activation report.
For the documentation group, include the new evidence explicitly:

```text
git add docs/adr/0011-constrained-provisioning-lock.md docs/development-status.md docs/phase03-03-final-verification-attempt.md
git diff --cached --check
git diff --cached
git commit -m "docs: record conditional lock acceptance and blocked database verification"
```

If earlier preparation changes are still uncommitted, record their prerequisite
implementation and test groups first; do not include unrelated files or stage all.
No push or later-phase authorization is implied.
