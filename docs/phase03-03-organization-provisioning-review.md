# Phase 03.03.3 organization provisioning: implementation and owner review

**Completed verification supersedes historical gates below, 2026-12-27:** owner-approved 15432 recovery and isolated migration/grants succeeded. All 78 PostgreSQL cases and 353 full-suite tests pass; the owner formally accepted the reviewed scope on 2026-12-27. See [final evidence and recorded scoped acceptance](phase03-03-acceptance-review.md). The earlier preparation/failure narrative is preserved; 03.04 implementation remains unauthorized.

**Historical checkpoint:** activation preparation and the replacement lock-capability proposal are now documented in [the 2026-12-27 preparation review](phase03-03-activation-preparation-review.md). Original hashes/grants/results below describe the earlier artifacts. The revision link follows its new prepared location; live execution remains unapproved.

**CODEX ASSISTED — internal implementation/offline verification completed for owner
review, 2026-12-25. No migration, grant or database write executed.**

## Scope, authority and interrupted-work audit

**Accepted baseline:** the owner accepted Phase 03.03.2's 241 tests, 47 PostgreSQL
cases, zero skips and scoped permissions. Those are previous verified results, not
a new organization-schema database run. The owner explicitly authorized organization
implementation, then asked to resume and audit the ten already-edited files. This
overrides the older AGENTS.md phase wording only for this named implementation scope;
all execution/next-phase restrictions remain. See [AGENTS.md](../AGENTS.md),
[ADR 0008](adr/0008-organization-saas-model.md), [ADR 0009](adr/0009-account-provisioning-admission.md),
the [lifecycle plan](phase03-03-lifecycle-plan.md) and [security model](security-model.md).

`git status`, tracked diffs and the contents of all ten organization-work files were
reviewed before resuming. Untracked files do not appear in ordinary `git diff`, so
their contents were inspected directly. Existing unrelated modifications, earlier
accepted-but-uncommitted identity work and an unrelated untracked item were preserved.

| Previously edited file | State on resume and retained/completed behavior |
|---|---|
| [identity/models.py](../backend/src/pipesentinel/identity/models.py) | Receipt model already present, with short stable uniqueness/FK names; retained and formatted. It intentionally places model metadata ahead of live schema. |
| [database/models.py](../backend/src/pipesentinel/platform/database/models.py) | Receipt metadata export already present; retained. |
| [errors.py](../backend/src/pipesentinel/identity/errors.py) | Six fixed safe organization domain errors already present; retained. |
| [organization_policy.py](../backend/src/pipesentinel/identity/organization_policy.py) | Immutable server user-ID admission already implemented; retained. |
| [organization_schemas.py](../backend/src/pipesentinel/identity/organization_schemas.py) | Strict frozen request DTO and validators already implemented; retained. |
| [organization_repository.py](../backend/src/pipesentinel/identity/organization_repository.py) | Actor lock, scoped receipt lookup and three insert methods already implemented; retained. |
| [organization_services.py](../backend/src/pipesentinel/identity/organization_services.py) | Main atomic/retry flow already implemented. Added explicit locked-actor equality check and suppressed serializer input warnings before revalidation. |
| [migration proposal](../backend/migrations/versions/0002_org_provisioning.py) | Additive migration and guarded downgrade already drafted. Froze CHECK names with `op.f` to prevent naming-convention duplication. Kept outside `versions`. |
| [test_database.py](../backend/tests/test_database.py) | Expected pending model count was already updated from nine to ten. Retained; this is a model test, not a live-schema claim. |
| [organization unit tests](../backend/tests/test_organization_provisioning.py) | Initial **54 tests passed** on audit. Retained all cases; added same-actor lock, query/lock projection, commit-failure and malformed-model warning coverage. |

**Incomplete on resume:** PostgreSQL test preparation, offline proposal checks/rendered
SQL, exact grant packet, architecture refinement and implementation report. These
were completed without discarding/duplicating the existing flow.

**Potential inconsistencies identified:** full CHECK names could be prefixed again by
Alembic's naming convention (fixed/tested); typed Pydantic objects can be constructed
without validation and serializer warnings may echo input (revalidation retained,
warnings suppressed/tested); model metadata includes an unapplied table and existing
live integration harnesses still assume `0001_foundation` (explicitly gated below,
not hidden by weakening schema checks).

## Implemented behavior and boundaries

The independent server-owned organization policy admits a frozenset of internal user
UUIDs. None/empty policy denies without a query. An admitted account is not automatically
admitted to tenant creation. No policy is configured in application composition, and
no endpoint/client flag was added. The service accepts a verified external principal,
not an internal user-ID parameter. It resolves that identity inside every attempt,
checks active status and policy, locks the user row, verifies the same user remains
active, then performs the command. Unknown identities never trigger account creation.

The strict Pydantic request permits only `request_key`, `name`, `slug`. UUID input
must be typed (or parsed from JSON by Pydantic), nonzero; name is a strict string,
1..150 raw characters, nonblank after trimming and without Unicode control/format
categories. Slug is 1..100 lowercase ASCII alphanumeric segments separated by single
hyphens; it is rejected rather than silently rewritten. Extra owner/user/organization/
role/status fields are forbidden. Copies/model_construct are revalidated at the
service boundary without input-bearing serializer warnings. These are internal
request/domain-result types; no HTTP route or new response handler is installed.

One fresh service transaction:

1. Resolve verified issuer/subject -> active account, check explicit organization
   admission, lock/recheck the actor row using `FOR UPDATE`.
2. Read a receipt only by `(resolved actor UUID, request UUID)`; no slug-based or
   unscoped recovery query.
3. Identical normalized name/exact slug returns the original organization/membership
   IDs with `created=False`, after checking current organization/membership are active,
   role is owner and membership belongs to that actor. Changed content raises a fixed
   idempotency conflict. Inactive/broken receipt state is denied, never recreated.
4. Otherwise insert organization using database UUID/defaults, insert first membership
   with the resolved user and literal `owner`, then insert the immutable receipt.
   Return frozen IDs/created result only after successful transaction exit. No workspace
   or workspace grant is created.
5. Exact organizations slug/PK collisions become sanitized organization conflicts.
   Only SQLSTATE 23505 on `app.organization_provisioning_requests`, constraint
   `uq_org_provisioning_actor_key`, permits whole-transaction rollback/retry. Three
   attempts maximum; every attempt re-resolves/rechecks admission/status. Other SQL
   errors and ambiguous commit outcomes become sanitized unavailable errors.

The actor row lock serializes that user's requests and blocks status updates during
creation. Different actors are arbitrated by global slug uniqueness. User status
could change after commit; future status/membership writers still require the accepted
owner-continuity protocol. No suspension/demotion/transfer behavior is implemented.
No exactly-once delivery claim: retrying the same actor/key recovers a committed result.

Safe domain codes: `organization_provisioning_denied`, `invalid_organization_request`,
`organization_conflict`, `organization_idempotency_conflict`, `organization_unavailable`,
`organization_provisioning_unavailable`, plus existing account-state errors. No SQL,
provider detail, raw payload, other tenant ID or token is interpolated into them.
HTTP status mappings remain future API work, not implemented responses.

## Exact schema and migration proposal

[ADR 0010](adr/0010-organization-provisioning-receipts.md) records the design and
alternatives. A new additive table is required for durable, process-independent retry
state. No existing table is altered, and no new dependency is required.

| Column | Definition |
|---|---|
| id | UUID primary key, `gen_random_uuid()` default |
| creator_user_id | UUID NOT NULL; RESTRICT FK to users |
| request_key | UUID NOT NULL; actor-scoped retry key |
| name | VARCHAR(150) NOT NULL; canonical input; nonblank CHECK |
| slug | VARCHAR(100) NOT NULL; same canonical slug-format CHECK as organizations |
| organization_id | UUID NOT NULL; unique, RESTRICT FK to organizations |
| created_at | TIMESTAMPTZ NOT NULL; `now()` default |

Additional UNIQUE `(creator_user_id, request_key)` and composite RESTRICT FK
`(organization_id, creator_user_id)` -> organization membership's existing unique
`(organization_id, user_id)`. A receipt cannot exist without its creator's membership.
The database FK alone does not assert active/owner role; the service does. There are
eight named constraints and three implicit unique B-tree indexes (PK + two UNIQUEs),
with no additional standalone index or extension. Actor/key and organization-leading
indexes cover lookup and these FK checks without redundant indexes.

Refinements to the original plan: use conventional UUID PK plus actor/key UNIQUE
rather than a compound PK; use server-generated organization IDs rather than app
IDs, avoiding runtime INSERT(id); and add the membership-pair FK. The record stores
typed canonical input, no raw JSON/token or email. Retention is indefinite in this
slice; no expiration/cleanup job is enabled. The receipt is not an audit system.

Files kept in **migrations/proposals**, not discovered as Alembic revisions:

- [0002_org_provisioning.py](../backend/migrations/versions/0002_org_provisioning.py):
  proposed revision `0002_org_provisioning`, down-revision `0001_foundation`. Live
  upgrade requires exact test target, migrator, schema owner, restricted flags and
  exact schema/org approval markers. It creates only the receipt table and closes
  its inherited PUBLIC/runtime privileges; it issues no GRANT.
- [0002_org_provisioning.sql](../backend/migrations/proposals/0002_org_provisioning.sql):
  normalized offline operation SQL, checked byte-for-byte against the proposal and
  exact model constraint names. **Review artifact only**; it does not manage Alembic
  version state and is not a substitute for approved revision activation.
- [0002_org_provisioning_grants.sql](../backend/migrations/proposals/0002_org_provisioning_grants.sql):
  exact proposed seven column grants with transaction/target/revision/role guards.

Rollback is deliberately conservative: no offline destructive SQL. Online downgrade
requires the exact isolated test approvals, locks the receipt table ACCESS EXCLUSIVE,
checks it is empty and drops only that table. Nonempty receipts refuse rollback;
there is no cascade or data deletion. Existing organizations/memberships are never
removed by this proposal. After data exists, plan a forward correction or a separately
approved maintenance process instead of pretending downgrade is non-destructive.

## Proposed privileges — NOT executed

Existing five SELECT/four INSERT identity/account columns remain unchanged. Add only:

```sql
GRANT UPDATE (display_name) ON TABLE app.users TO pipesentinel_app;
GRANT SELECT (id, status) ON TABLE app.organizations TO pipesentinel_app;
GRANT INSERT (name, slug) ON TABLE app.organizations TO pipesentinel_app;
GRANT SELECT (id, organization_id, user_id, role, status)
ON TABLE app.organization_memberships TO pipesentinel_app;
GRANT INSERT (organization_id, user_id, role)
ON TABLE app.organization_memberships TO pipesentinel_app;
GRANT SELECT (creator_user_id, request_key, name, slug, organization_id)
ON TABLE app.organization_provisioning_requests TO pipesentinel_app;
GRANT INSERT (creator_user_id, request_key, name, slug, organization_id)
ON TABLE app.organization_provisioning_requests TO pipesentinel_app;
```

PostgreSQL row locks require UPDATE privilege on at least one column of the table being locked.
The proposed user grant **also allows actual SQL display-name updates**; it must not
be sold as lock-only authority. This service issues no UPDATE. A constrained SQL
operation is an alternative requiring a separate privileged-code review. No user
status UPDATE, membership UPDATE, DELETE, whole-table access, contact-email read,
receipt ID/time read, explicit generated-ID INSERT, sequence, CREATE, PUBLIC, role-
membership or default-privilege grant is proposed. Minimal RETURNING lists require
only organization/membership ID SELECT; receipt insert uses `.inline()`.

Column privileges do not enforce row authorization: compromised runtime SQL could
insert an orphan organization, attach an owner or forge receipts directly. The normal
service enforces atomic ownership, but this is not a database-wide tenant security
guarantee. Shared/public use remains gated on authorization/isolation/audit work.

## Actual verification evidence

| Check | Observed outcome |
|---|---|
| Initial existing focused tests on resume | **54 passed**, before changes |
| Focused organization + offline proposal checks | **72 passed** after completion |
| `.venv\Scripts\python.exe -m pytest -q -m 'not integration' -p no:cacheprovider --basetemp=.pytest-tmp-phase03-03-3-unit --tb=short` | **266 passed, 63 deselected, one existing warning**, **293.74 s** in the final captured run |
| `pytest --collect-only` | **329 collected**, not a full-suite execution |
| Organization PostgreSQL collection | **16 cases collected**, no fixture execution |
| Ruff lint/format `src tests migrations scripts` | Passed; **56 Python files** formatted |
| Mypy `src migrations scripts` | Passed; **38 source files** |
| Existing uv executable: `pip check` | **42 packages checked, all compatible** |
| Existing uv executable: `lock --check --offline` | Passed; **43 packages resolved**, no lock rewrite |
| Read-only canonical runtime check on `pipesentinel_test` | Receipt table absent; user display-name UPDATE, organization INSERT/SELECT and membership role INSERT all **false** |
| Git whitespace, new-file whitespace, local documentation links | Passed; only existing LF/CRLF conversion warnings. Frozen `0001_foundation.py` has no diff. |

The final test command's tool transport interrupted output capture; the already-running
process was inspected and its completed output recovered (exit 0), not assumed passed
or rerun against a different target. Its elapsed time is recorded as observed, not
as a benchmark or an explained performance result. The existing Starlette/HTTPX warning
remains. Initial lint/import/context-manager findings were corrected; serializer-warning
and exact constraint-name regressions were added. No functional database result is
invented from compilation or test collection.

Offline proposal checks cover staged-head isolation, SQL/model names, three RESTRICT
FKs, exact grants, wrong target/role/missing approval/unsafe schema ownership/role flags,
empty-only locked downgrade and nonempty/offline downgrade refusal. Mocked guards and
unit transactions do not prove PostgreSQL locking or durability.

No DDL, grant, account/organization INSERT/UPDATE/DELETE, migration roundtrip, Docker
operation, `.env`/credential/dependency change, commit or push ran in this implementation
resume. The only database interaction was the read-only test-target capability check.
Whitespace and local-link validation passed, including the normalized SQL artifact.

## Prepared PostgreSQL tests and pending activation compatibility

[test_postgres_organization_provisioning.py](../backend/tests/integration/test_postgres_organization_provisioning.py)
requires the separately approved exact-target marker, explicit isolated URLs/consent,
revision `0002_org_provisioning`, expected owners/inventory, restricted roles and empty
domain tables. It contains no DDL or GRANT. Runtime credentials perform service calls;
the existing test-only migrator seeds synthetic accounts and deletes only known test
namespaces/IDs in dependency order, with RESTRICT stopping unexpected references.
Do not run with another suite or migration roundtrip concurrently.

The 16 prepared cases cover successful org/active-owner/receipt commit; default denial;
suspended/archived actors; identical retry; changed name/slug under a reused key;
same slug under a new key; the same key for distinct actors; eight concurrent same-
actor requests; cross-actor slug contention; failure after each of three writes;
constructed invalid requests; and exact effective privileges/actual negative SQL.
Unauthorized owner/user/role/ID fields are also covered by strict offline schema tests.

**Important pending state:** model metadata now contains ten domain tables, while the
approved database and executable Alembic head remain at nine domain tables /
`0001_foundation`. This is intentional until review; it is not schema compatibility.
`upgrade head` cannot apply the staged proposal. Existing baseline integration
fixtures still expect revision 0001, fixed table counts and the older ACL matrix.
Before any future complete database-inclusive run, the approval execution step must
activate the reviewed revision and align those fixture revision/count/ACL/roundtrip
restoration expectations with the new head, retaining all denial/safety assertions.
Do not bypass metadata comparison or skip cases to claim that gate passed. No such
activation/legacy-fixture rewrite was performed in this resume.

All **63 database cases** were deselected for the current run because the organization
schema/grants are unapproved and model metadata is ahead of the database. The earlier
47-case accepted baseline is preserved as historical evidence. A new full live suite
or verified organization concurrency is **not** claimed.

## Owner-review checklist and knowledge guide

**DO IT YOURSELF — review before execution:**

- [ ] Trace verified issuer/subject -> active internal actor -> independent server
  admission -> row lock/recheck. Explain why no supplied user ID can become owner.
- [ ] Review all ten audited files and the focused changes; confirm no duplicate
  implementation and no unrelated owner edits were discarded.
- [ ] Accept/revise ADR 0010's actor-key namespace, normalized payload, immutable
  receipt retention, surrogate UUID PK and membership-pair FK.
- [ ] Explain three transaction outcomes: new creation, identical retry after lost
  response, and failure after owner INSERT. State which rows survive each.
- [ ] Walk through same-actor concurrency and different-actor slug contention.
  Explain why a uniqueness error must roll back the whole attempt before retry.
- [ ] Review all seven proposed grants, especially the real SQL UPDATE capability
  added solely to support user-row locking; consider the constrained-function alternative.
- [ ] Review proposal activation and the required legacy fixture compatibility work;
  do not move/copy the proposal or apply grants without explicit approval.
- [ ] If approving later execution, name only existing `pipesentinel_test`, exact
  revision/files/roles/grants and synthetic committed setup, concurrency tests, scoped
  cleanup and empty-only roundtrip. Verify actual target/owners/roles/data first;
  stop on unexpected state. No development migration/grant is included.
- [ ] Require actual 16-case/runtime/constraint/rollback evidence, all baseline cases
  and a zero-skip full suite after approval before accepting database verification.

**INTERVIEW READY:** explain row versus process locks; the additional privilege needed
for a row lock; UUID uniqueness versus authorization; why a receipt FK does not prove
owner role; why the actor UUID scopes a client retry key; how an ambiguous commit is
recovered; why zero tables with RLS means this is not tenant isolation; and what unit
tests, offline SQL rendering and live PostgreSQL tests each can and cannot establish.

Remaining risks: token-type/human-subject policy, JWKS size/global refresh bounds and
deployment log redaction are still unresolved; a manually constructed Python principal
is not cryptographic proof; admission policies are server snapshots, not immediate
revocation infrastructure; lifecycle writers need owner-continuity rules; audit,
quotas, RBAC/RLS and shared-deployment gates remain. No public endpoint, organization
management, invitation, transfer, identity link or account suspension was added.

## Separate conventional commit proposals

Inspect existing staged content and each full diff. Much of the accepted identity
baseline remains untracked/uncommitted; record that baseline separately first or
review a combined history deliberately. The following groups concern only this
organization slice and assume its imported accepted baseline is already staged/
recorded as appropriate. No command below has run automatically.

```text
git add backend/src/pipesentinel/identity/organization_policy.py backend/src/pipesentinel/identity/organization_schemas.py backend/src/pipesentinel/identity/organization_repository.py backend/src/pipesentinel/identity/organization_services.py backend/src/pipesentinel/identity/errors.py backend/tests/test_organization_provisioning.py
git diff --cached --check
git diff --cached
git commit -m "feat(identity): add policy-gated atomic organization provisioning"

git add backend/src/pipesentinel/identity/models.py backend/src/pipesentinel/platform/database/models.py backend/migrations/proposals/0002_org_provisioning.py backend/migrations/proposals/0002_org_provisioning.sql backend/migrations/proposals/0002_org_provisioning_grants.sql backend/tests/test_organization_migration_proposal.py backend/tests/test_database.py
git diff --cached --check
git diff --cached
git commit -m "feat(db): propose durable organization provisioning receipts"

git add backend/tests/integration/test_postgres_organization_provisioning.py
git diff --cached --check
git diff --cached
git commit -m "test(identity): prepare organization provisioning concurrency checks"

git add docs/adr/0010-organization-provisioning-receipts.md docs/phase03-03-organization-provisioning-review.md docs/development-status.md
git diff --cached --check
git diff --cached
git commit -m "docs(identity): record organization design and owner review gates"
```

Stop at the organization provisioning review boundary. No commit, push, live schema
change or next phase is authorized by this report.

References reviewed 2026-12-25: [PostgreSQL SELECT locks/privileges](https://www.postgresql.org/docs/18/sql-select.html),
[PostgreSQL transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html),
[INSERT privileges](https://www.postgresql.org/docs/18/sql-insert.html),
[SQLAlchemy transactions](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html),
[Pydantic models](https://docs.pydantic.dev/latest/concepts/models/).
Official documentation describes upstream mechanics, not proof of the pending integration.
