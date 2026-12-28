# ADR 0009: Explicit admission before internal account provisioning

Status: **Owner accepted within the reviewed Phase 03.03 internal implementation/local-verification scope, 2026-12-27.** Default-deny admission is retained; no
production admissions or public route are enabled. The owner accepted the cumulative
78 PostgreSQL cases and 353-case suite, zero skips, following earlier resolver/account
slice acceptance. See [final scoped acceptance](../phase03-03-acceptance-review.md)
and the historical [account review](../phase03-03-account-provisioning-review.md).

## Concept and need

Authentication establishes an external issuer/subject identity. Admission determines
whether PipeSentinel permits that identity to create an internal account. Neither
operation grants organization membership or tenant permissions. A token signature,
an email match or membership at a generally trusted provider does not by itself
express the application's account-creation policy.

The lifecycle plan listed trusted-provider self-registration as an assumption needing
acceptance. This slice selects a stricter rule instead: **deny provisioning unless
the trusted server has explicitly admitted that exact verified issuer/subject pair**.
OWASP recommends deny-by-default authorization and checking permissions for each
operation [OWASP authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
(reviewed 2026-12-25). This decision is not implementation of general RBAC.

## Decision and operation

Use an immutable `ProvisioningPolicy` containing a frozenset of approved
`VerifiedPrincipal` values. An omitted policy or its default empty set denies before
database access. A trusted application composition boundary must construct the policy
after an operator reviews the provider's human-subject contract and exact identities.
No runtime configuration loader or API wiring is supplied here. Never construct this
policy from request data, user IDs, emails, arbitrary token claims or a client flag.

Check admission on every provisioning invocation, including retries for an existing
account. A removed admission cannot keep invoking this command with a stale client
assertion; replacing the immutable server policy is the future trusted caller's
responsibility. Admission revocation does not suspend an account or revoke its
separate organization permissions. Ordinary identity resolution remains independent.

Accepted commands supply only verified principal and display name. Issuer/subject
stay exact and case-sensitive. Email is not accepted. Internal UUID, status and
timestamps are database generated; contact email starts NULL. Return only UUID and
whether this call created the account. This keeps response data and SELECT privileges
minimal. The existing read-only resolver retains its behavior.

Persist user and identity in one explicit service-owned transaction. Reuse the unique
issuer/subject constraint to decide competing inserts; roll back the entire losing
attempt before looking up the winner. Retry only that exact PostgreSQL unique conflict
and bound attempts to three. No identity reassignment, account merge or membership
creation occurs. An existing suspended/archived account rejects provisioning and is
never reactivated. Existing active profiles are never overwritten by a retry.

## Alternatives and tradeoffs

- Provider-wide self-signup is convenient but may admit machine/service accounts or
  users outside the intended installation. It requires a reviewed provider/token
  profile and abuse/registration controls absent from this phase.
- Invitations, entitlement claims or a dedicated approval table can scale admission
  and revocation, but require authenticated issuance, persistence, audit and policy
  design. Those are separately reviewable future options, not dependencies now.
- First-signup ownership/bootstrap shortcuts risk making the first valid token
  privileged. No such shortcut is selected.
- A small explicit allowlist is easy to test, requires no schema/dependency change,
  and fits a local owner-led installation. It is operationally manual and is a
  snapshot: it is not an enterprise entitlement system or an immediate revocation
  service. No configuration is silently enabled by the library implementation.

Federated applications commonly separate authentication from local-account admission;
the suitability of this manual rule is a PipeSentinel design choice, not a benchmark
or a compatibility claim. For richer onboarding, propose a replacement ADR using
measured operational needs and the later authorization/audit design.

## Security limits and review gates

Python types do not prove verification: only a trusted caller may supply
`VerifiedPrincipal`. The current verifier's access-token-type, human-subject and
JWKS/log-redaction gates remain unresolved. An allowlist does not cure a confused
token verifier. No public registration endpoint is introduced.

The two exact database INSERT column grants were separately owner-approved and
verified only in `pipesentinel_test`; no development/shared-deployment grant is
authorized. They are database capabilities, not row-level enforcement: compromised runtime SQL could
associate a new identity with an existing user despite application policy. Do not
claim tenant isolation or production readiness. A constrained database operation is
an alternative requiring its own privileged-code review before shared deployment.

Owner acceptance criteria: explain exact admission versus authentication; confirm
default denial and no client-derived admission; review the transaction/race tests;
then accept/revise this admission decision using the executed isolated test evidence.
Keep every later lifecycle/organization/API phase outside this decision.
