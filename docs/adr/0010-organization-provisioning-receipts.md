# ADR 0010: Atomic initial ownership with actor-scoped provisioning receipts

Status: **Implemented and locally verified in pipesentinel_test, 2026-12-27;
final scoped owner acceptance pending.** The owner approved exact isolated migration,
grants and synthetic verification after preserved-volume endpoint recovery. The
receipt revision is applied only in that test database. [ADR 0011](0011-constrained-provisioning-lock.md)
replaces the historical display-name UPDATE proposal with the tested constrained
function capability. See the [acceptance evidence](../phase03-03-acceptance-review.md).
Historical alternatives below remain context, not current runtime grants.

## Concept and decision

An organization is a tenant ownership boundary. Creating its first owner is part of
creating the tenant; a half-completed operation must not be acknowledged. A retry
receipt records which actor and request key created which organization. It allows
recovery after commit when the caller never received the result.

Use an independent immutable, server-owned `OrganizationProvisioningPolicy` containing
admitted internal user UUIDs. Default/empty/omitted policy denies. Account admission
in ADR 0009 does not imply organization admission. A verified external principal is
resolved afresh inside each attempt; only its active, admitted internal user can own
the new tenant. No request-supplied user, organization, owner, role or status field
is accepted. No policy is configured or exposed through a management endpoint here.

In one service-owned transaction, resolve identity, check account/admission, lock
that user's row FOR UPDATE, revalidate active status, then look up the actor/key
receipt. Identical canonical name/slug returns the original IDs. Changed content
conflicts. Otherwise insert organization, active owner membership and immutable
receipt, then return only after commit. Creation does not create workspaces/grants.

Actor row locks serialize simultaneous requests by that user and block concurrent
user status updates while creation commits. Global slug uniqueness arbitrates
different actors. Exact actor/key unique conflicts roll back the entire attempt
before a bounded fresh-transaction retry. Later user/membership changes still need
the accepted owner-continuity protocol; this is not its implementation.

## Durable schema and refinements to the lifecycle plan

Propose one additive `organization_provisioning_requests` table: UUID ID, creator
UUID, request-key UUID, canonical name/slug, organization UUID, creation timestamp.
Unique `(creator_user_id, request_key)` is the retry namespace. Unique organization
ID prevents two creation receipts for one organization. Three RESTRICT foreign keys
bind creator to user, organization to organization, and `(organization_id,
creator_user_id)` to the existing unique membership pair. A receipt therefore cannot
exist without its creator's organization membership. Role/active checks remain in
the service; a foreign key does not prove that membership is an active owner.

The plan's compound primary key is represented instead by the same compound UNIQUE
plus the project's conventional UUID primary key. Organization UUIDs use existing
database defaults, so no client/app-assigned organization ID INSERT permission is
needed. The receipt is inserted last with non-null FKs inside the same transaction;
there is no committed pending state. Three implicit unique indexes (PK and two
UNIQUEs) cover actor/key lookup and organization/creator FK prefixes; no standalone
index is proposed. No email, raw credential or arbitrary request JSON is retained.

Retain receipts indefinitely in this slice; no deletion/expiration task is added.
This costs storage and constrains future deletion/retention workflows. Receipts are
deduplication state, not an audit trail. Snapshot canonical input avoids hashing or
canonical-JSON dependencies. Retries compare name after trimming and the exact strict
slug; a different key and an already-used slug is a conflict, not a recovery shortcut.

## Alternatives and tradeoffs

- Slug-only retry identity confuses another actor's conflict with a retry and cannot
  safely authorize recovery. An in-memory cache cannot survive processes/restarts.
- A general idempotency framework or reservation state machine could support more
  commands but adds unnecessary mutable states and schema now.
- Serializable transactions need whole-transaction retry and still require unique
  constraints. Advisory locks avoid a row-lock privilege but do not protect status
  unless every status writer adopts the same protocol.
- The selected row lock requires UPDATE privilege on at least one user column.
  Proposed UPDATE(display_name) **also permits actual SQL updates of that column**;
  it is not a lock-only capability. No profile-update operation is implemented.
  A constrained privileged database function is an alternative requiring separate
  design/review. No SECURITY DEFINER function is introduced here.

This fits the accepted shared-schema modular monolith and synchronous access. It
does not implement generic RBAC, RLS, owner transfers, invitations, account suspension,
identity linking or a publicly exposed tenant API. Column privileges cannot enforce
the service's actor policy against arbitrary compromised SQL. Keep shared deployment
blocked on the existing authorization, audit and isolation gates.

## Verification and execution gate

Unit tests cover policy, ownership, revalidation, canonical requests, replay/conflict,
rollback, precise integrity-error handling and bounded retry. Migration SQL is rendered
offline and checked against named model constraints; proposal downgrade refuses live
development targets, missing approval, and nonempty receipts. Prepared PostgreSQL
tests require exact isolated target/revision and separately approved grants/setup/
cleanup. They do not install migrations or grants themselves.

See the [organization review](../phase03-03-organization-provisioning-review.md) for
actual results, precise grants, known activation compatibility work and owner checklist.
Do not treat pending model metadata or collected database tests as an applied schema
or verified concurrency result.

Official references reviewed 2026-12-25: [PostgreSQL SELECT/row locks](https://www.postgresql.org/docs/18/sql-select.html),
[transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html),
[INSERT privileges](https://www.postgresql.org/docs/18/sql-insert.html), and
[SQLAlchemy transaction contexts](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html).
These describe upstream behavior; they do not prove this pending integration works.
