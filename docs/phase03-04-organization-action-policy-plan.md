# Phase 03.04 organization action policy — owner implementation plan

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.

**2026-12-28 assisted design request:** the owner explicitly requested repository
review and a complete matrix proposal. See [03.04.1 authorization matrix and approval
packet](phase03-04-authorization-matrix.md). Its business rules and assessment-only
execution boundary were owner approved before implementation, which is now scoped owner accepted. The earlier
owner-led exercise below remains learning context, not an additional approval loop.

**CODEX ASSISTED — LEARN FIRST, 2026-12-27. Proposal for immediate owner review;
implementation not authorized.** Prerequisite evidence: [accepted 03.03 verification](phase03-03-acceptance-review.md)
has passed and is formally owner accepted within scope. The owner now requests the matrix-design exercise; its approval is required before implementation, and practical work remains owner-led.
No implementation, grant, migration, infrastructure action or new API is included here.

## Concepts and accepted boundaries

Authentication identifies an external issuer/subject. An internal active account is
resolved from it. Membership connects that account to an organization; a role and
explicit action policy determine which organization-management command is allowed.
A request organization UUID selects a resource and never establishes permission.

The initial decision is the conjunction of server-observed facts: active user,
active organization, active matching membership, correct organization ownership and
an allowed role/action/target combination. Unknown actions and incomplete/unrecognized
state deny. This policy must be checked inside the service transaction; a cached
membership or caller's role/tenant header is not sufficient. Pure policy tests can
prove decisions, while real PostgreSQL tests must prove lookups and state boundaries.

Action-based RBAC is used to make permissions explicit and reviewable. Alternatives
include scattered role checks (easy to omit or disagree), a general policy engine
(additional operational/dependency cost), and attribute-based policy (useful when
resource/target attributes grow). A small typed matrix with server-owned facts fits
this modular monolith. Revisit complexity when concrete rules justify it; add no
package or general authorization framework merely for this slice.

**Accepted constraints:** owner/admin/member organization roles; only owners manage
owners; administrators cannot promote/demote/revoke owners by relabeling a request.
Every human needs explicit workspace grants for pipeline/incident data. Organization
roles confer no implicit observations:write or workspace bypass. Human and machine
principals remain separate. Global identity linking/status mutation are deferred;
workspace authorization is 03.05, producer authentication 03.06, trusted context/RLS
03.07, HTTP adapters 03.08, audit/retention 03.09 and cumulative review 03.10.

## Required matrix and unresolved action details

| Action category | Owner | Admin | Member / machine | Required target checks |
|---|---|---|---|---|
| Manage owner membership | Eligible by role | Deny | Deny | Current target role/state from server; owner continuity before any future mutation |
| Manage non-owner members | Eligible by role | Eligible by role | Deny | Cannot use this action to affect an existing owner or assign owner |
| Create workspace | Eligible by role | Eligible by role | Deny | Organization active; creation is not an implicit workspace data grant |
| Manage producer credentials | Eligible by role | Eligible by role | Deny | Owning organization/workspace matched; issuance/revocation deferred to explicit later implementation |
| Pipeline or incident read/write | Requires workspace authorization | Requires workspace authorization | Requires workspace authorization / machine policy | No organization-role shortcut; actual workspace enforcement belongs to 03.05 |
| Submit observations | Deny as human role | Deny as human role | Separate scoped producer only | No new producer path in 03.04 |
| Unknown/unimplemented action | Deny | Deny | Deny | No fallback allow |

Role eligibility is not permission to implement every command. The owner must expand
the matrix to precise action names, distinguish organization metadata reads/updates,
membership admission/change/revocation, self-actions, role transitions and target
status behavior. Workspace self-grant rules remain restricted/audited and need an
explicit action design; creating a workspace must not silently satisfy them.

## DO IT YOURSELF — sequential slices and measurable acceptance

### A. Policy design and independent explanation

Use the [exercise deliverable below](#matrix-exercise-deliverable-before-code). Deliver a complete action/role/target/state matrix and at least two adversarial
examples per management category. Cover active/suspended/archived user/organization,
active/suspended/revoked membership, missing membership, unknown role/action, another
organization's target, self-action and admin targeting an owner. Explain which rules
are already accepted and which need a new owner decision. Submit before code.

Acceptance: no blank/default-allow matrix cells, no owner/admin workspace bypass,
no caller-derived authority, and all deferred commands explicitly unavailable. Explain
role versus permission and an alternative design in your own words. Stop for review.

### Matrix exercise deliverable before code

**LEARN FIRST:** an action is the exact operation; the actor is the verified caller;
a role describes that caller's organization membership; the target is the object or
membership being affected. Permission depends on their combination and current
server-observed state. Role eligibility alone is insufficient. For example, an admin
may be eligible to manage non-owners but cannot use that path against an owner.
A workspace grant is a separate resource permission; creating a workspace does not
implicitly grant its creator access to pipeline/incident data.

**DO IT YOURSELF:** prepare a Markdown matrix for review; no Python, SQL, grants,
routes, environments or infrastructure changes yet. Use one row per precise
actor/action/target/state scenario, with these columns:

| Action | Actor kind and org role | Actor/org/membership state | Target type, org, current role/state | Workspace grant if relevant | Self-action? | Allow / deny / deferred | Reason and failure behavior | Required server evidence / concurrency rule | Positive or negative test |
|---|---|---|---|---|---|---|---|---|---|
| Fill independently | Fill | Fill | Fill | Fill or not applicable | Fill | Fill explicitly | Fill | Fill | Fill |

Cover organization metadata operations; non-owner membership admission/change/
revocation; owner promotion/demotion/removal; workspace creation; workspace data
access; credential management versus observation submission; and unknown actions.
Treat future commands as deferred rather than implemented. Include actor/target in
different organizations, absent/revoked memberships, inactive actor/organization,
admin targeting an owner, self-promotion, the last active owner, concurrent owner
changes, and owners/admins without workspace grants. Do not trust client-supplied
roles, statuses, tenant headers, owner counts or UUID possession as evidence.

Expected deliverable: complete matrix, a short explanation of the trust boundary and
an alternative policy design, a list of genuinely undecided actions (including
workspace self-grants), and at least two adversarial cases per management category.
Acceptance: no empty/default-allow cells; every deny/deferred row explains why; every
allow row names server-side evidence; target-sensitive actions cannot bypass owner
protections; proposed tests cover both roles and states. Separate accepted rules from
new proposals and future invariants. A simple row CHECK or pure-policy unit test does
not establish last-owner continuity under concurrent writes.

**REVIEW AND VERIFY:** submit your matrix first. Codex reviews decisions, ambiguities
and test coverage; implementation waits for your explicit matrix approval. This task
is authorized design/learning work, not permission to implement Phase 03.04. When
implementation is later authorized, make your independent attempt before requesting
progressively stronger hints or a complete solution.

### B. Pure typed action policy and unit tests

After authorization, independently implement immutable server-owned policy inputs,
explicit actions and a sanitized deny result/error in the identity module. Keep it
independent of FastAPI, settings, SQL sessions and network calls. Reject malformed
or missing trusted facts; do not accept a raw client role as a trusted policy object.

Acceptance: table-driven tests cover every matrix cell and target-sensitive edge;
unknown actions/states deny; mutation inputs cannot relabel an owner as a non-owner;
workspace/machine operations never become allowed from an organization role alone.
No DB schema/grants, API mounting or hidden admission configuration. Existing 03.03
unit/security tests remain unchanged except justified integration adaptations.

### C. Transaction-scoped organization access resolution

After policy review, independently add narrow repository projections and an explicit
application service that derives account and membership from the verified principal
and requested organization selector. Check all relevant database statuses inside the
same service-owned transaction. Return an immutable action context only for the
requested operation; do not cache it as future authorization or read full ORM graphs.

Proposed files: identity action policy/schema, organization access repository/service,
unit tests, and an isolated PostgreSQL test module. Existing id/status and membership
projection grants may suffice for the read-only checks; prove this using runtime
credentials. Do not broaden grants or introduce a migration merely for convenience.
If additional columns or privileged paths are needed, prepare the exact proposal for
review first. Keep global lookup/RLS compatibility visible for 03.07.

Acceptance: populated runtime resolution succeeds only for the matching active
organization/member/action; cross-organization requests and target IDs do not leak
authorization; revocation/status changes observed before a new invocation deny;
failures roll back/return a clean session; infrastructure errors remain sanitized.
No new HTTP route, account creation on lookup, membership mutation or workspace grant.

### D. Live policy regression and owner review

Only after exact test-write/cleanup scope approval, use the existing isolated
127.0.0.1:15432/pipesentinel_test harness. Seed tracked synthetic users/organizations/
memberships with the test migrator, execute policy resolution with runtime, and clean
only tracked records. Extend head ACL denial checks rather than relaxing them. Preserve
all existing migration guards and the 78-case baseline; new meaningful cases increase
the total. No database operation is authorized by this planning document.

Acceptance: complete action matrix and cross-organization/status negatives pass,
all prior cases pass with zero skips, exact runtime grants/defaults remain unchanged
unless separately approved, full suite/Ruff/format/mypy/dependency/lock checks pass,
and evidence distinguishes executed cases from future commands. Owner reviews the
scope, explanations and residual limits before accepting the subphase.

## Membership mutation and owner-continuity gate

If 03.04 is expanded to execute owner/member changes rather than determine action
eligibility, treat that as a separate authorized slice. Before code or UPDATE grants,
specify exact commands, target binding and lock protocol: affected users in stable
UUID order, then organization locks in stable order, recheck active-owner count using
active users and memberships under lock, reject loss of the last active owner, and
require every writer to participate. No additional user lock after an organization
lock. Global status management remains deferred; its future writers must follow
the same invariant and need a reviewed operator/recovery authority.

Require real concurrent two-owner demotion/revocation tests, rollback/failure paths,
same-actor/target races and no invariant violation after commit. Do not claim an
owner-continuity implementation from pure role-policy tests. Leave mutation commands
unavailable until their privileges, transactional protocol and audit requirements are
approved. No blanket membership UPDATE/DELETE or casual definer function expansion.

## Review checkpoints and commit suggestions

**INTERVIEW READY:** explain why an owner can manage an organization yet cannot read
pipeline data without a workspace grant; why an admin cannot operate on an owner via
the non-owner path; why transaction-local observation is not indefinite permission;
and why last-owner continuity requires real concurrent writers, not a row CHECK.

Suggested future conventional commits after authorized independent work and review:

```text
docs(authz): define organization action matrix and denial cases
feat(identity): enforce explicit organization action policy
test(identity): verify organization policy with runtime PostgreSQL roles
docs: record phase 03.04 verification and residual gates
```

Keep focused unit tests with the feature; integration/security evidence belongs in
the test commit. Exact file staging commands follow the owner's implementation diff,
not invented files. No estimated deadline permits skipping independent attempts or
security gates. Phase 03.05–03.10 and Phase 04 cannot be claimed complete by this plan.
