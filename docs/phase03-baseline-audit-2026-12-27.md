# Phase 03 baseline audit and organization verification approval plan

**Completed verification supersedes historical gates below, 2026-12-27:** owner-approved 15432 recovery and isolated migration/grants succeeded. All 78 PostgreSQL cases and 353 full-suite tests pass; the owner formally accepted the reviewed scope on 2026-12-27. See [final evidence and recorded scoped acceptance](phase03-03-acceptance-review.md). The earlier preparation/failure narrative is preserved; 03.04 implementation remains unauthorized.

**Current supersession notice, 2026-12-27:** the owner has resolved the workspace-grant and lifecycle-deferral decisions. Windows excludes 55432; a reviewed [host-port migration procedure](postgres-host-port-migration.md) prepares 15432 on the exact existing volume. Old target/decision statements below are historical. Recreation and the revised exact endpoint still await approval; prior artifact hashes remain unchanged.

**Historical checkpoint:** activation preparation and the replacement lock-capability proposal are now documented in [the 2026-12-27 preparation review](phase03-03-activation-preparation-review.md). Original hashes/grants/results below describe the earlier artifacts. The revision link follows its new prepared location; live execution remains unapproved.

**CODEX ASSISTED — REVIEW AND VERIFY, 2026-12-27.** This is an audit and
proposal, not execution approval. Stop before database changes and Phase 03.04.
Phase 04 cannot yet be declared ready. Today's deadline does not replace exit gates.

## Evidence and current boundary

**Verified observations:** inspected repository instructions, roadmap, development
status, security model, system architecture, API contracts, testing strategy,
ADRs 0001–0010, the three Phase 03.03 implementation review reports and lifecycle
plan, relevant source, migration proposals, integration fixtures and runner.
The database action matrix was also inspected to reconcile authorization claims.
No live database or Docker inspection was performed today. Database state below is
historical repository evidence until an approved preflight reproduces it.

Audited HEAD: `65aa06c` (`docs: update phase 03.03 development progress and review gates`).
Initial Git status had no tracked modifications or staged changes and two unrelated
untracked files: `tatus` and the filename Git displays as
`"\357\200\272 redesign PipeSentinel README and visuals\357\200\242"`.
Both were preserved without inspecting their contents.

Recent history already separates identity implementation (`40b6e86`), models
(`32067c4`), migration proposals (`db9ef37`), resolver/account/organization tests
(`6c958e5`, `ea7e9cb`, `dee4cbf`), regressions (`edff8e4`), configuration and
documentation. Earlier review instructions describing these files as uncommitted
are historical; do not repeat those staging/commit recipes blindly.

**Accepted decisions, as recorded in the repository:** Phase 02 local acceptance;
03.01 architecture; 03.02 bearer verification with residual gates; and 03.03.1–.2
local verification acceptance. This audit does not independently establish the
historical owner conversations. ADRs 0009 and 0010 still say Proposed; local test
approval is distinct from design acceptance or enabled admission.

| Subphase | Implementation observed | Completion/evidence boundary |
|---|---|---|
| 03.01 Architecture | Monorepo, modular monolith, synchronous database access, organization tenancy and separate human/machine direction recorded | Accepted architecture; documentation conflicts below need resolution before policy implementation |
| 03.02 Human bearer verification | RS256, issuer/audience/time/required-claim checks, discovery/JWKS adapter, sanitized auth errors and `/api/v1/auth/me` | Owner acceptance recorded; fresh offline regressions pass; token type, human-subject contract, JWKS bounds/global policy and deployment logs remain open |
| 03.03 Identity/account/organization lifecycle | Exact identity resolver; default-deny atomic account creation; default-deny organization service, strict internal schema, owner creation and durable receipt model/proposal | .1/.2 historical accepted PostgreSQL evidence; .3 offline verified today, live migration/ACL/concurrency verification pending; lifecycle/API scope incomplete |
| 03.04 Organization action policy | Membership/status persistence exists; no general action-policy implementation found | Future feature; no owner-management/last-owner enforcement verified |
| 03.05 Workspace authorization | Workspace and grant models/constraints exist | Future feature; no explicit workspace authorization service verified |
| 03.06 Producer authentication/scopes | Credential/scope models and verifier read protections exist | Future feature; no credential issuance/verifier/authentication or scope enforcement implemented |
| 03.07 RLS/context/grants/pooling | Engine/session pooling and database target guards exist | Future security controls; no tenant RLS policies or trusted tenant-context implementation found; current live ACLs uninspected |
| 03.08 Protected management routes | Health, readiness and external-identity route only | Future feature; no account/organization/workspace management routes mounted |
| 03.09 Audit/retention/security regressions | Focused authentication/provisioning tests; strategy documents | Partial tests only; audit persistence/retention workflows and comprehensive authorization regressions absent |
| 03.10 Final evidence/owner review | Historical slice reports | Not complete; no cumulative Phase 03 acceptance evidence |

The requested 03.04–03.10 numbering is used here for status classification. The
checked-in roadmap names those later areas collectively rather than specifying
separate detailed exit criteria for every number. Their execution plan is deferred
under the owner's final instruction to prepare only this audit and 03.03 plan now.

## Fresh checks against this working tree

Commands ran from `backend` with the existing `.venv/Scripts/python.exe`.
No package installation, synchronization, environment configuration edit or live
database-inclusive runner was executed. Test temporary output and mypy cache went
to Windows TEMP; pytest/Ruff persistent caches were disabled for the listed checks.

| Command/check | Actual outcome |
|---|---|
| `python -m pytest -q -m 'not integration' -p no:cacheprovider --basetemp="$env:TEMP\pipesentinel-phase03-audit-20261227" --tb=short`, with process-local `PYTHONDONTWRITEBYTECODE=1` | **266 passed, 63 deselected**, one Starlette/HTTPX deprecation warning, 4.97 s |
| `python -m pytest --collect-only -q -p no:cacheprovider` | **329 collected**, 0.41 s; collection is not execution |
| `python -m ruff check --no-cache src tests migrations scripts` | Passed |
| `python -m ruff format --check --no-cache src tests migrations scripts` | Passed; 56 files already formatted |
| `python -m mypy --cache-dir "$env:TEMP\pipesentinel-phase03-audit-mypy" src migrations scripts` | Passed; 38 source files |
| Existing documented absolute uv path: `pip check` and `lock --check --offline` | Both could not launch: PowerShell did not recognize that executable path. `Get-Command uv` also returned no command. Installation absence is not established; checks remain unverified today |
| `git diff --check` before documentation addition | Passed |

The recorded 241-test/47-PostgreSQL account baseline and 187-test/36-PostgreSQL
resolver baseline were not reproduced today. None of today's 63 deselected database
cases is claimed passed. Historical package compatibility/lock results are not
current evidence or a vulnerability assessment.

## Blocking documentation and scope decisions

1. AGENTS.md and roadmap still say 03.03 is unauthorized, while development status
   and ADR 0010 record later slice authorizations. Today's request authorizes this
   audit/plan only. Reconcile the boundary using exact owner decisions before execution.
2. Development status's historical foundation table still says account/organization
   provisioning is not implemented and identity database verification is pending.
   Security/testing/architecture headers also contain earlier-stage claims. Preserve
   historical counts, but clearly distinguish them from current implementation.
3. Security model and ADR 0008 require explicit workspace grants for all human
   pipeline/incident reads. Database-design section 12 and architecture passages
   imply organization-wide owner/admin access. The owner must confirm one matrix,
   including self-grants, before 03.04/03.05. Do not implement an implicit bypass.
4. The lifecycle plan covers linking, status authority, API schemas/body limits and
   contracts beyond the current internal services. Successful linking has no proof
   adapter/durable one-use intent; status mutation has no approved authority or
   owner-continuity implementation. Account and organization HTTP routes are absent.
   Owner must explicitly accept a narrowed 03.03 scope with deferrals, or authorize
   additional independent implementation slices. Unavailable routes are a safe
   boundary, not evidence those features are complete.
5. The plan's app-generated organization ID/compound receipt PK were superseded by
   ADR 0010's server-generated ID, surrogate receipt PK and actor/key UNIQUE plus
   membership-pair FK. Internal `request_key` is a body field in the service schema;
   a future HTTP Idempotency-Key mapping remains a contract decision.

## LEARN FIRST: what organization verification must prove

A transaction commits organization, initial owner membership and receipt together.
A receipt survives a lost response and permits an identical authorized retry to
recover the committed IDs. Its key is scoped to the resolved actor, so another
person's matching UUID cannot reveal the result. This is durable retry handling,
not exactly-once delivery and not an audit trail.

The service resolves exact issuer/subject inside each attempt, requires an active
internal user and an independent server-owned organization allowlist, locks that
user row and rechecks status. It never takes an owner UUID from the request. A
Python `VerifiedPrincipal` object is structurally constructible; the eventual trusted
caller must obtain it from the verifier. Current database tests intentionally create
synthetic principals and do not prove real-provider token or human-subject behavior.

Database uniqueness and locks work across sessions/processes; a process-local lock
or SELECT-before-INSERT alone cannot settle these races. The user lock serializes
same-user creation and blocks concurrent status updates during that transaction.
Later status/owner writers still need a common continuity protocol. Serializability
or advisory locks are alternatives with different retry/protocol costs, already
discussed in ADR 0010. A live race test must exercise independent committed sessions.

Column grants restrict SQL capabilities, not ownership of rows. In particular,
`UPDATE(display_name)` supports the selected locking approach but also authorizes
actual display-name updates. Direct compromised runtime SQL could forge associations,
memberships or receipts within its grants. A constrained database operation is an
alternative requiring separate design and privileged-code review. This local slice
cannot establish tenant isolation or justify shared deployment.

## Exact proposed migration and grant approval scope

**Proposal only:** existing `pipesentinel_test`, loopback endpoint port **55432**,
existing `pipesentinel_migrator` and `pipesentinel_app`; database owner expected
`pipesentinel_admin`, `app`/table owner expected `pipesentinel_migrator`.
No database creation, development connection, credential/role changes, Docker work,
default-privilege remediation, new runtime DELETE or shared/public exposure.

Approval artifacts, SHA-256 of the current bytes:

| File | SHA-256 |
|---|---|
| [Proposed revision](../backend/migrations/versions/0002_org_provisioning.py) | `ED25BF72C86D4F03D269549F70C7D1257F1B36861B7D19B4363609DCC33783F0` |
| [Offline review SQL](../backend/migrations/proposals/0002_org_provisioning.sql) | `05ABC6BDC374DD335DD9A9921985F05D3FC863AE8B5D4024D1079F289006B811` |
| [Exact grants](../backend/migrations/proposals/0002_org_provisioning_grants.sql) | `A73B10B428167778F06E9538FF8B892457C462C81EAD8CA465DE0052FF00694D` |

The additive revision `0002_org_provisioning`, parent `0001_foundation`, creates only
`app.organization_provisioning_requests` and revokes inherited runtime/PUBLIC table
access on that table. It adds seven non-null columns, eight named constraints and
three implicit unique indexes. Three RESTRICT FKs bind user, organization and creator
membership pair. They do not assert membership role/status. No existing foundation
revision is to be rewritten. Review SQL does not manage Alembic revision state.

Preserve the previously approved five SELECT and four INSERT column capabilities.
The seven new grant statements add precisely:

| Table | SELECT additions | INSERT additions | UPDATE additions |
|---|---|---|---|
| users | None | None | display_name |
| organizations | id, status | name, slug | None |
| organization_memberships | id, organization_id, user_id, role, status | organization_id, user_id, role | None |
| organization_provisioning_requests | creator_user_id, request_key, name, slug, organization_id | creator_user_id, request_key, name, slug, organization_id | None |

The resulting effective matrix is **17 SELECT, 14 INSERT and one UPDATE column
capabilities**, no whole-table grants. Runtime must still lack email/contact reads,
receipt ID/time reads, explicit generated-ID inserts, status/owner/identity updates,
DELETE, CREATE, administrative flags and role memberships. Inspect PUBLIC, inherited
role capabilities and default ACLs rather than relying on grant-script text alone.

### Gate A — independent preparation and review, no live writes

**DO IT YOURSELF:** after explicit authorization for this preparation, independently
prepare a focused activation/fixture patch for review. Do not move the proposal into
`versions` or execute it during this audit waiting period.

Acceptance criteria for that future patch:

- One executable head after approved activation; preserve exact reviewed revision
  operations/guards and frozen 0001. Recompute hashes for any changed artifact.
- Update proposal-path/head tests in `test_organization_migration_proposal.py` to
  validate the accepted revision rather than asserting it remains unexecutable.
- Split `test_migrations.py`'s frozen 0001 rendering from new head rendering; keep
  byte-for-byte 0001 evidence and add reviewed head SQL/count/guard evidence.
- Align `test_postgres.py`, `test_postgres_identity_resolution.py` and
  `test_postgres_account_provisioning.py` revision expectations, inventory, metadata,
  effective ACL assertions, negative statements and roundtrip restoration. New head
  has ten domain tables plus Alembic, **11 total**. Keep 0001-specific closed-access
  behavior explicitly tested; replace only permissions deliberately approved at head.
- Roundtrip must restore exactly the prior four grant statements plus seven new
  statements under exact-target approval, and retain actual unauthorized SQL denials.
  Review every statement that now legitimately succeeds rather than deleting tests.
- Keep all consent/unsafe-target/nonempty/inventory checks. Review the runner and
  fixture lifecycle so no fixture silently performs unapproved migrations or grants.
- Add live receipt constraint checks (actor/key uniqueness, organization uniqueness,
  missing creator/membership/organization, malformed name/slug and RESTRICT behavior)
  and controlled status-lock interleaving if not covered by the submitted patch.
  The current 16 organization cases do not directly establish all those properties.
- Tighten cleanup to recorded synthetic IDs/namespaces; review cross-actor slug-race
  cleanup carefully. Unexpected references must stop cleanup, never trigger CASCADE,
  TRUNCATE or broader deletion. No runtime cleanup privilege.

Activation/fixture edits are not made here. Their final diff must be reviewed before
Gate B execution approval; approving these current SQL artifacts alone does not
approve an unseen fixture rewrite.

### Gate B — exact isolated execution approval, after patch review

Owner approval must identify the reviewed patch/revision and exact seven grants,
explicitly acknowledge the real display-name UPDATE capability, and include committed
synthetic setup, independent runtime concurrency tests, scoped migrator cleanup,
and an empty-only schema roundtrip. Record security-design acceptance separately
from test-operation approval. If the owner rejects the lock grant, stop for an
alternative design; do not substitute broader privileges.

Proposed execution order after approval:

1. Privately load canonical runtime/migration values; derive only the test database
   name in memory. Pin both child canonical settings to the isolated target, remove
   legacy overrides, reject URL query overrides, verify matching loopback/55432 roles
   before connecting. Never print secrets or put URLs in command arguments.
2. Read-only preflight with both logins: actual database/user/server identity,
   database/schema/table owners, restricted flags including replication/BYPASSRLS,
   zero unexpected memberships, exact 0001 inventory/revision, nine empty domain
   tables, five SELECT/four INSERT baseline capabilities, no unexpected PUBLIC/table/
   column/default grants. Stop on mismatch, inaccessible credentials or unexpected
   rows; do not reset credentials, recreate infrastructure or repair ACLs implicitly.
3. Activate only the reviewed revision and run the additive Alembic upgrade to
   `0002_org_provisioning` as migrator. Use exact approval markers. Confirm 11-table
   inventory, owners, constraints/defaults/indexes, revision and metadata alignment.
   Inspect the new table's closed ACLs before applying the exact grant transaction.
4. Apply the seven reviewed grants as migrator, verify effective capabilities in the
   same transaction, then commit. Confirm positive narrow projections/inserts/lock
   using runtime credentials and actual 42501 denials for unapproved SQL.
5. Run organization PostgreSQL tests first, alone. Require one org/active-owner/
   receipt, default denial, inactive actor denial, actor-scoped same-key behavior,
   identical replay returning original IDs, changed payload conflicts, slug conflicts,
   eight simultaneous same-actor calls converging and cross-actor slug contention.
   Capture fresh-connection counts after commit and each rollback fault after all
   three writes; verify retry after rollback. Use bounded barriers/timeouts.
6. Prove receipt constraints and lock/status interleavings with the reviewed added
   tests. A lost-response retry test proves stored-result recovery; it does not prove
   a live network interruption or ambiguous-commit failure experiment.
7. Confirm all ten domain tables empty after scoped cleanup. Run all PostgreSQL
   cases and then the cumulative full suite sequentially with the reviewed guarded
   runner. Preserve empty-only downgrade refusal and exact grant restoration. No
   parallel migration roundtrip/race suites. Require zero skipped database cases.
8. Fresh post-suite read-only inspection: revision/head, metadata, exact inventory/
   owners, empty domain tables, 17/14/1 column matrix, no broader grants/defaults/
   memberships. Recheck Ruff/mypy/dependency consistency/offline lock and whitespace.
   Record actual collected/executed counts and warnings; added tests may exceed 329.
9. Present evidence and remaining limitations for owner acceptance. No development
   upgrade, Phase 03.04 or commit follows automatically.

Future runner command shape, **not executable authorization**:

```text
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- tests/integration/test_postgres_organization_provisioning.py -q -p no:cacheprovider --tb=short
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -m integration -q -p no:cacheprovider --tb=short
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -q -p no:cacheprovider --tb=short
```

All three exact-target markers must be supplied privately in the reviewed child
environment: `PIPESENTINEL_TEST_IDENTITY_READ_APPROVED`,
`PIPESENTINEL_TEST_PROVISIONING_APPROVED` and
`PIPESENTINEL_TEST_ORGANIZATION_PROVISIONING_APPROVED`, each `pipesentinel_test`.
The runner itself supplies explicit test URLs and schema consent; it does not set
those three approvals. Do not run these commands against current unaligned fixtures.

If migration/grant execution fails, stop and inspect transaction/revision/ACL state.
Do not assume all steps committed or automatically undo them. The proposed receipt
downgrade requires exact test approval, an exclusive table lock and empty receipts;
the full roundtrip additionally requires all domain tables empty. Nonempty state
requires owner-reviewed forward correction or separately scoped maintenance.

## Remaining security and final-acceptance gates

**03.02 residuals:** approve a provider-compatible, disjoint access-token profile
and human-subject policy; test ID-token rejection, wrong/missing markers and audience
overlap. Bound actual JWKS reading/parsing/key count, including chunked/no-length
responses; retain fail-closed cache behavior and inspect delegated fetch redirects.
Decide multi-process refresh/egress/outage policy. Verify redaction in the actual
server/proxy/tracing deployment. Discovery's byte bound does not bound delegated
JWKS downloads; a one-client race test does not establish a global refresh budget.
These require separate authorized hardening work, not incidental edits in this audit.

Before enabling local lifecycle mutation routes, resolve token-type/human-subject and
JWKS-bound decisions and verify their implementation. Before any shared use, require
all residuals plus authorization, tenant isolation, narrow lookup, quotas, audit,
retention/recovery and operational gates. Test-only synthetic principals do not enable
those routes. Existing development future-table defaults remain a historical risk
requiring separately scoped approval; this plan changes none of them.

Receipts currently have indefinite retention and restrictive references; that has
storage/deletion implications needing later retention review. Admission allowlists
are immutable snapshots rather than immediate revocation infrastructure. Linking,
operator status authority, emergency last-owner recovery and public onboarding remain
explicitly unresolved. No evidence here establishes production readiness.

## Owner task, approval boundary and commit suggestions

**DO IT YOURSELF:** review ADRs 0009/0010, trace the transaction and exact ACL matrix,
and choose the 03.03 completion scope. Acceptance: explain the surviving rows after
success, response loss and failure after owner insertion; distinguish application
ownership checks from database row isolation; accept/revise the lock privilege.
Then authorize the independent activation/fixture preparation if desired. Wait for
review of that concrete patch before approving live operations.

**INTERVIEW READY:** why is `(issuer, subject)` different from email; why does a UUID
not grant ownership; why does rolling back only the receipt INSERT fail atomicity;
why can a receipt FK not guarantee an active owner; why must recreated tables regain
only exact approved ACLs; what does each offline/live test actually prove?

Suggested separate future conventional commits, only after owner authorization and
relevant verification: `docs: reconcile phase 03 scope and approval boundaries`,
`feat(db): activate reviewed organization provisioning receipts`,
`test(db): align fixtures and verify provisioning permissions and races`, and
`docs: record phase 03.03 isolated verification and residual gates`.
Any 03.02 hardening belongs in separate focused `fix(auth): ...` commits with tests.
No commit or push was performed in this audit.

**Changed file:** this audit/plan only. No source, migrations, grants, `.env`,
credentials, dependency files, Docker resources or development database changed.
Next action is owner scope/design review and authorization for the independent
preparation task. Exact live execution approval remains a later, separate gate.

This report makes repository-specific observations; it does not introduce newly
verified upstream compatibility/security claims. Existing external references and
their historical review dates remain in the source ADRs/reports and were not
revalidated against upstream documentation during this local audit.
