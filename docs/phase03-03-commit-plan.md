# Remaining Phase 03.03 changes: responsibility-based commit plan

**CODEX ASSISTED — reviewed 2026-12-27. Commands for the owner; none executed by
Codex.** Phase 03.03 is formally owner accepted within the [reviewed scope](phase03-03-acceptance-review.md).
This document grants no commit/push, database or 03.04 implementation permission.

## Latest Git baseline and private-file exclusion

The initial review saw HEAD 65aa06c and pending implementation/endpoint changes.
History advanced during the session; the final reviewed HEAD is **ff442d3**,
`docs: update phase 03 development status and security gates`. Current history now
records the recovery/endpoint work (2e9549a, 38fe22d), configuration tests (1fe512c),
PostgreSQL integration changes (c4e47ee), ADRs (9e39f21), operational recovery docs
(1f189d8), architecture (1e578d4), lifecycle review (2ec2c9a), verification evidence
(2b8b3ba) and development status (ff442d3). The remaining reviewed changes are
**documentation only**. Do not rerun old staging recipes for already-recorded code,
migration moves, grants or mixed port/security hunks. Codex issued no commit command.

`git status`, current diffs and commit history were reviewed again against that
HEAD. The index has no staged changes. `.env` is ignored and untracked; root
`.gitignore` excludes `.env`, `.env.*`, .secrets, .aws and key files, while allowing
`.env.example`. A private exact-value check found no current saved database
credentials in the index or relevant versionable working files; a final index check
also confirms this against the latest HEAD. This is current-tree/index evidence,
not a complete historical secret audit. Do not force-add private/generated files.
Two unrelated untracked files, `tatus` and the README-redesign-named file Git displays
with escaped Unicode, remain excluded.

Before future staging, verify the baseline is still current and inspect any existing
index/new owner edits rather than clearing them automatically:

```text
git status --short
git log -15 --oneline
git diff --stat
git diff --cached --name-only
git check-ignore -v -- .env backend/.env .env.local
git ls-files -- .env
```

The last command must print nothing. `.env.example` is an intentional tracked
template and must contain placeholders only. No actual `.env`, credential,
generated artifact, Docker/database operation or test rerun belongs in these groups.

## 1. Accepted architecture and security scope

Responsibility: record scoped owner acceptance in ADRs and the identity/API/tenant
boundaries, retain explicit workspace grants for every human, and preserve precise
lifecycle/security deferrals. No new authorization implementation is present.

```text
git add -- docs/adr/0008-organization-saas-model.md docs/adr/0009-account-provisioning-admission.md docs/adr/0010-organization-provisioning-receipts.md docs/adr/0011-constrained-provisioning-lock.md docs/api-contracts.md docs/database-design.md docs/system-architecture.md docs/security-model.md docs/phase03-03-lifecycle-plan.md
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -m "docs(security): accept scoped provisioning and retain authorization gates"
```

Review that HTTP adapters remain 03.08, successful linking/global status management
remain separately authorized v0.7 work, and proof/authority/owner-continuity/audit/
RBAC/RLS/shared-deployment requirements have not been waived. Current internal
inactive-state denial and provisioning guarantees remain accepted and implemented.

## 2. Accepted PostgreSQL recovery and operational evidence

Responsibility: record formal acceptance of the already-executed 55432-to-15432
recovery, exact existing volume/cluster preservation and historical procedure.
These are documentation changes, not permission to repeat container recreation.

```text
git add -- docs/postgres-host-port-migration.md docs/operations.md docs/development-environment.md
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -m "docs(operations): accept preserved-cluster PostgreSQL port recovery"
```

## 3. Formal acceptance, evidence history and project boundary

Responsibility: record the owner's formal scoped acceptance based on 78 PostgreSQL /
353 full-suite passes, zero skips and successful static verification. Preserve initial
failure history, historical endpoints/counts and all remaining security gates.

```text
git add -- AGENTS.md docs/development-status.md docs/roadmap.md docs/testing-strategy.md docs/phase03-03-acceptance-review.md docs/phase03-baseline-audit-2026-12-27.md docs/phase03-03-activation-preparation-review.md docs/phase03-03-final-verification-attempt.md docs/phase03-03-organization-provisioning-review.md
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -m "docs: record formal scoped phase 03.03 owner acceptance"
```

Review explicit limits: entire Phase 03 is not complete; production authentication/
authorization and tenant isolation are not accepted. No additional SQL/grant/role/
credential/Docker change, code implementation, commit or push is authorized merely
by this acceptance record.

## 4. Owner-led 03.04 matrix exercise and handoff

Responsibility: explain the matrix learning task, deliverable, negative cases and
approval gate, and retain this updated staging inventory. No Python/SQL/API work.

```text
git add -- docs/phase03-04-organization-action-policy-plan.md docs/phase03-03-commit-plan.md
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -m "docs(authz): define owner-led organization authorization matrix exercise"
```

The matrix must be explicitly owner approved before implementation. The primary
developer independently prepares it; Codex reviews before any practical slice.

## Final review

These four groups cover every remaining reviewed Phase 03.03/documentation change
and the requested next exercise. No file-level hunk splitting is now needed, because
the earlier implementation and endpoint work is already recorded. Recheck status
before using the commands; do not follow the earlier superseded implementation recipe.

```text
git status --short
git diff --check
git diff --cached --name-only
git ls-files -- .env
git log -4 --oneline
```

After the owner executes authorized commits, only unrelated owner changes should
remain, and `.env` must still be absent from tracked files. Inspect uncertainty;
never stage everything or discard changes. Do not run `git add .`, `git add -A`,
`git commit -a`, resets or a push as part of these instructions. No code/test/database
change was made by Codex during this formal acceptance-recording turn.
