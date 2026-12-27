# Phase 03.04 organization action policy — owner implementation plan

**CODEX ASSISTED — LEARN FIRST, 2026-12-27. Proposal for immediate owner review;
implementation not authorized.** Prerequisite evidence: [03.03 verification](phase03-03-acceptance-review.md)
has passed; owner acceptance and explicit 03.04 slice authorization are still needed.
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

Deliver a complete action/role/target/state matrix and at least two adversarial
examples per management category. Cover active/suspended/archived user/organization,
active/suspended/revoked membership, missing membership, unknown role/action, another
organization's target, self-action and admin targeting an owner. Explain which rules
are already accepted and which need a new owner decision. Submit before code.

Acceptance: no blank/default-allow matrix cells, no owner/admin workspace bypass,
no caller-derived authority, and all deferred commands explicitly unavailable. Explain
role versus permission and an alternative design in your own words. Stop for review.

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
