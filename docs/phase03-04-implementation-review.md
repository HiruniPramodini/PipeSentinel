# Phase 03.04 implementation and scoped acceptance review

**CODEX ASSISTED — REVIEW AND VERIFY, 2026-12-28.** P1–P8 and Phase
03.04.1 are owner accepted. Implementation and verification of 03.04.2–03.04.7
are complete within the assessment-only boundary. **The owner formally accepted
Phase 03.04.1–03.04.7 on 2026-12-28**, subject to the complete and consistent
implementation review/checklist. This recording review confirmed the scoped
checklist is complete; remaining later-phase gates are outside this acceptance. No commit, push or Phase 03.05 implementation was performed.

## Implemented behavior and flow

Trusted verifier composition supplies a `VerifiedPrincipal`; caller input supplies
an action, organization selector and bounded intended changes/target selectors.
The public `assess_organization_action` service validates these contracts, requires
a fresh session, opens a transaction and resolves one bounded SQL statement.
Exact issuer/subject mapping, active user, requested organization, actor membership
and action-specific target state come from existing runtime-readable columns.
The pure policy returns immutable ALLOW, DENY or DEFERRED eligibility and discards
the evidence. No returned context authorizes a later transaction.

Unknown actions, invalid/inconsistent evidence, inactive actors and foreign targets
fail closed. Target membership joins bind both membership ID and organization ID.
No caller role, status, trusted-context object or workspace-grant flag is accepted.
An ALLOW has `operation_available=False`; implicit Boolean conversion raises an
error to discourage accidental use as an executable grant. These are integration
guardrails, not protection against malicious code inside the trusted process.

## Approved matrix traceability

| Decision | Implementation | Evidence |
|---|---|---|
| P1 owner-only administrator management | Explicit admin promote/demote/remove branches; current target role checked | 78 role/action cells; protected-target and persisted-role tests |
| P2 name-only metadata changes | Exact changed-field whitelist; owner/admin eligibility | Name whitelist and mutation-smuggling unit tests |
| P3 active-member basic metadata eligibility | Common active-account/org/membership gate | Role/action cells and inactive PostgreSQL cases; no new data projection |
| P4 restricted active-member directory eligibility | Read assessment only, no listing/data return | Directory PostgreSQL test also proves display_name SELECT remains denied |
| P5 ordinary-member admission eligibility | Existing active user, no existing membership, no self-enrollment | Candidate and persisted no-enrollment/no-reinstatement tests |
| P6 eligible ordinary targets only | Target status/role binding, self-action and elevation checks | Target binding, cross-org substitution and self-promotion tests |
| P7 ownership/deletion/lifecycle deferred | Explicit deferred branches; unauthorized roles still deny | Exhaustive role/action cells and protected-target tests |
| P8 assessment only | Resolver-backed entry, minimal immutable result, no writers/routes | Service contract, fresh-resolution, snapshot and privilege tests |

The 26-action enum includes deferred future actions so unknown or unsupported
workflows cannot accidentally inherit organization-role authority. Pipeline/incident
assessments deny with unavailable workspace evidence: existing runtime grants do
not expose workspace grants, and this phase does not expand them. Every human,
including owners/admins, still needs an explicit workspace grant.

## Source and test files

- `backend/src/pipesentinel/identity/organization_actions.py`: typed actions, strict
  request contract, minimal result and private evidence representation.
- `backend/src/pipesentinel/identity/organization_action_repository.py`: bounded,
  narrow, organization-bound trusted evidence query without autoflush or locks.
- `backend/src/pipesentinel/identity/organization_action_policy.py`: explicit pure
  action/role/target policy, active-state gates and deferred branches.
- `backend/src/pipesentinel/identity/organization_action_services.py`: public fresh
  resolution boundary, sanitized persistence failures and transaction ownership.
- `backend/tests/test_organization_action_policy.py`: 149 unit/contract/query tests.
- `backend/tests/integration/test_postgres_organization_actions.py`: 28 live cases
  using restricted runtime reads and exact tracked synthetic fixture cleanup.

Architecture, security, API, database, testing, roadmap, status, AGENTS, ADR 0008,
the approved matrix and the earlier implementation plan carry the current decision
and supersession. Earlier pending acceptance documentation remains preserved.

## Isolated database safety and exact capabilities

Fresh read-only preflight passed before live tests: loopback
`127.0.0.1:15432/pipesentinel_test`, PostgreSQL 18.7, intended
`pipesentinel_migrator`/`pipesentinel_app` roles, expected owners, 11 tables,
revision `0002_org_provisioning`, ten empty domain tables, function definition and
ACLs, restricted role flags, no memberships or unexpected PUBLIC/default grants.
Runtime retains exactly 17 SELECT and 14 INSERT columns, zero UPDATE columns and
one approved function EXECUTE. No workspace/name/display_name read expansion,
whole-table grant, CREATE/TEMP, migration or new grant was introduced.

| Unchanged reviewed artifact | SHA-256 |
|---|---|
| `backend/migrations/versions/0002_org_provisioning.py` | `1E63C46EDF72A96A746F0ED7C01CDE9ECA1A38835F8ABFD98CF8B54998D609EE` |
| `backend/migrations/proposals/0002_org_provisioning.sql` | `4042DB130FB10CFA65E998DF30651CEA41754B970A7B1EBF428ABFD40C7EFE0D` |
| `backend/migrations/proposals/0002_org_provisioning_grants.sql` | `8C830C6C080B9A95AE8B414254E93FA3D9B0F4D485C62942E62813417AD5BA84` |

Test URLs were restricted to the isolated database in process memory. The private
`.env`, dependency manifest and lockfile hashes were unchanged before/after tests.
No development SQL, credential/configuration edit or Docker operation occurred.
The existing full-suite empty-test-database migration roundtrip restored previously
approved schema/grants; this is regression coverage, not a new grant proposal.
Post-suite fresh owner/head/function/ACL checks passed and all ten domain tables
were empty again.

## Actual execution evidence

| Check | Result |
|---|---|
| Focused new unit tests | 149 passed |
| Focused new PostgreSQL tests | 28 passed, 11.47 s |
| Complete database-inclusive regression, including strengthened concurrent target-role test | **530 passed, zero failures/skips, 58.78 s** |
| PostgreSQL cases included in full suite | 106: existing 78 plus new 28 |
| Ruff lint | Passed across source/tests/migrations/scripts |
| Ruff formatting | 64 files already formatted |
| Mypy | Passed, 42 source files |
| Existing uv dependency compatibility | Passed, 42 packages |
| Existing uv offline lock consistency | Passed, 43 packages resolved |
| Documentation local file links and trailing whitespace | Passed, 25 Markdown files, zero errors |
| Git whitespace check | Passed; repository LF/CRLF conversion notices only |

One existing Starlette/HTTPX TestClient deprecation warning remains; dependencies
were not upgraded to silence it. Initial Ruff findings were corrected before final
checks. No failing pytest run was needed for this implementation. A documentation
update command using bare `python` could not launch because that command was not
on PATH; it made no edits. PowerShell and the existing backend virtual environment
completed the updates and link checks without reinstalling anything.

## Security review and limitations

The evidence resolver uses one statement snapshot, not independent mutable reads.
Tests cover revocation committed before resolution, concurrent changes after a
snapshot, and fresh denial on the next assessment; target-role concurrency receives
the same treatment. An overlapping old snapshot can still return ALLOW eligibility.
No mutation concurrency, last-owner lock protocol or durable authorization claim
is made. Future mutation workflows must re-evaluate authorization and trusted evidence inside their appropriate
transaction boundary and enforce ownership continuity there.

No successful identity linking, status management, membership enrollment/removal,
ownership transfer, organization deletion, directory listing or metadata writer
is implemented. A directory ALLOW does not mean name/display_name columns can be
read. Admission eligibility is not consent or silent enrollment. Missing evidence
does not justify migrator-role fallback or caller assertions.

Internal reasons must not become public existence/status disclosures. Future HTTP
adapters must map safe codes, preserve verifier composition and redact logs.
Python types/private names are not proof of authentication; trusted process code
and the existing verifier remain assumptions. Compromise of runtime credentials
can bypass application policy within existing SQL capabilities. RLS/trusted context,
pooling isolation, producer separation and management routes remain later gates.
The Phase 03.02 token-type/human-subject profile, JWKS byte/key/global refresh and
deployment/proxy log-redaction gates remain open. No production-readiness or tenant
isolation acceptance is implied.

## Scoped acceptance checklist

- [x] Exact P1–P8 approval recorded; old broad administrator wording superseded.
- [x] Assessment contracts, trusted resolution and explicit policy implemented.
- [x] Unknown/inactive/foreign/inconsistent state fails closed.
- [x] No new writer, listing, HTTP route, migration or database grant.
- [x] Unit, live PostgreSQL, regression, type, lint and dependency checks pass.
- [x] Existing privileges and isolated schema restored; private files preserved.
- [x] Deferred lifecycle/workspace/last-owner obligations retained.
- [x] Owner formally accepted Phase 03.04.1–03.04.7 within this assessment-only scope on 2026-12-28.
- [x] Acceptance documentation distinguishes implemented assessments, approved policy, deferred execution and remaining security gates.

**Separate next-phase gate (not a missing 03.04 acceptance item):** Phase 03.05
implementation requires explicit approval of its authorization matrix and any
required database privilege changes. The entire Phase 03 authentication and
authorization system is not production-ready.

## Acceptance-recording verification

This documentation-only review checked Git status, diffs and the five latest
commits; HEAD remained `ff442d3`. The index remained empty. The existing 530-test
result and all quality/database evidence above are preserved as prior execution
evidence, not represented as a newly rerun suite. No implementation, database,
Docker, dependency or private-environment change was needed to record acceptance.
Fresh acceptance-recording checks passed: 25 Markdown files had zero local-file
link or trailing-whitespace errors; `git diff --check` passed; all three reviewed
artifact hashes matched. The scoped acceptance checklist has no unchecked items.
The Git index remained empty and private `.env` was confirmed ignored/untracked.

## Review and commit preparation

HEAD at acceptance review was `ff442d3`; this commit-preparation update does not
change or re-run implementation evidence. The index was empty at review. Preserve
the two unrelated untracked paths and private configuration. The commands below
stage every intended Phase 03.04 implementation, test and documentation file by
explicit path, including the documentation reconciliation needed to make the
accepted boundaries consistent. Review each staged diff before its commit. These
commands are prepared for owner execution only; nothing was staged or committed.

```cmd
git status --short
git diff --check
git diff --cached --name-only
REM Continue only if the index is empty, or after reviewing any existing staged changes.

git add -- backend/src/pipesentinel/identity/organization_actions.py backend/src/pipesentinel/identity/organization_action_repository.py backend/src/pipesentinel/identity/organization_action_policy.py backend/src/pipesentinel/identity/organization_action_services.py
git diff --cached --check
git diff --cached
git commit -m "feat(identity): assess organization actions from trusted evidence"

git add -- backend/tests/test_organization_action_policy.py backend/tests/integration/test_postgres_organization_actions.py
git diff --cached --check
git diff --cached
git commit -m "test(identity): cover organization action assessment boundaries"

git add -- AGENTS.md docs/adr/0008-organization-saas-model.md docs/adr/0009-account-provisioning-admission.md docs/adr/0010-organization-provisioning-receipts.md docs/adr/0011-constrained-provisioning-lock.md docs/api-contracts.md docs/database-design.md docs/development-environment.md docs/development-status.md docs/operations.md docs/phase03-03-acceptance-review.md docs/phase03-03-activation-preparation-review.md docs/phase03-03-final-verification-attempt.md docs/phase03-03-lifecycle-plan.md docs/phase03-03-organization-provisioning-review.md docs/phase03-04-authorization-matrix.md docs/phase03-04-implementation-review.md docs/phase03-04-organization-action-policy-plan.md docs/phase03-05-workspace-authorization-plan.md docs/phase03-baseline-audit-2026-12-27.md docs/phase03-03-commit-plan.md docs/postgres-host-port-migration.md docs/roadmap.md docs/security-model.md docs/system-architecture.md docs/testing-strategy.md
git diff --cached --check
git diff --cached
git commit -m "docs(auth): record phase 03.04 scoped acceptance and gates"

git status --short
git diff --cached --stat
git log -4 --oneline
git status --porcelain=v1
git diff HEAD --check
```

## Next owner-led review

**LEARN FIRST — DO IT YOURSELF — INTERVIEW READY.** Explain why authentication,
organization membership and workspace grants are distinct; why an ALLOW snapshot
cannot authorize a later write; and how revocation races should be handled by a
future writer. Review the [03.05 proposal](phase03-05-workspace-authorization-plan.md)
and supply the workspace action/role/resource matrix before implementation approval.
