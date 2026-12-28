# ADR 0011: Constrain organization provisioning to an actor-row lock capability

Status: **Owner accepted within the reviewed Phase 03.03 implementation/local-verification scope, 2026-12-27.** Exact reviewed migration/grants
were applied only to pipesentinel_test after approved 15432 recovery and full preflight.
All 78 PostgreSQL cases and the 353-test full suite pass, including runtime denial,
status recheck and transaction/pool lock-release tests. See the
[acceptance evidence](../phase03-03-acceptance-review.md). No shared-use approval.
Supplements [ADR 0010](0010-organization-provisioning-receipts.md).

## LEARN FIRST: requirement and choice

Provisioning must serialize commands by the same internal actor and recheck active
status after acquiring the lock. Ordinary SQL status updates must conflict with that
lock even if their writer does not know about provisioning. Organization, owner and
receipt must still commit or roll back together.

**Proposal:** replace the runtime UPDATE(display_name) capability with EXECUTE on
`app.lock_provisioning_actor(uuid)`. The fixed SQL function locks just the matching
`app.users` row FOR UPDATE and returns only id/status. No user data changes. It runs
as the existing restricted migrator, with SECURITY DEFINER, fixed `pg_catalog,
pg_temp` search path, qualified table/cast, UUID parameter, STRICT/VOLATILE and
PARALLEL UNSAFE. There is no dynamic SQL, user-supplied identifier, mutation, commit,
grant, role switch or generic query facility in its body. Creation and PUBLIC/runtime
EXECUTE revocation share the Alembic transaction; a separately approved script grants
only the runtime EXECUTE capability. Do not expose it through an HTTP route.

## Alternatives and tradeoffs

| Choice | Benefit | Limitation for this requirement |
|---|---|---|
| Direct SELECT FOR UPDATE plus UPDATE(display_name) | Existing implementation; ordinary status updates conflict | Runtime could update display_name on every user row, including other users, because no user-row RLS exists. A WHERE filter in the service is not a grant boundary |
| Transaction-scoped advisory lock | No user UPDATE grant; automatic transaction release | Cooperative protocol: ordinary status UPDATE does not acquire the advisory lock. Every status/owner writer must adopt the same namespace/key/order. UUID mapping needs a documented collision strategy; collisions may serialize unrelated actors |
| Constrained definer function, proposed | Preserves actual row locking and removes runtime user UPDATE | Adds privileged code and an EXECUTE capability needing source/owner/ACL review; caller can lock any known user UUID, not only itself |
| Separate lock table | Can isolate lock state | New persistent objects/permissions/cleanup and the same cooperative status-writer problem |
| Shared/key-share row locks | Less exclusive | Do not serialize creator commands sufficiently; row-locking SELECT still requires UPDATE privilege |
| Serializable isolation | Detects some conflicting histories | Does not remove row-lock privilege requirements or supply owner continuity automatically; adds retry/failure handling |

PostgreSQL documents the locking SELECT privilege requirement in [SELECT](https://www.postgresql.org/docs/18/sql-select.html).
It describes row/advisory lock lifetime and deadlocks in [explicit locking](https://www.postgresql.org/docs/18/explicit-locking.html).
Function ownership, execution defaults and safe definer search paths are covered in
[CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html).
Reviewed **2026-12-27**. These upstream mechanics do not verify this integration.

## Security and operational limits

This is the recommended production-oriented capability boundary for the current
requirements, subject to live verification. It is not a production-readiness claim.
Normal service admission still resolves verified identity, checks the independent
allowlist, and validates the returned actor/status. EXECUTE itself does not prove
ownership: compromised runtime SQL can lock another known user, creating availability
risk. Existing global id/status SELECT already exposes that projection. Existing
account/org/membership INSERT grants still permit direct-SQL abuses beyond this
function; row authorization and narrow provisioning remain later security gates.

The lock belongs to the caller's transaction and must release on commit, rollback,
or connection-close rollback. Never use session advisory locks in the pool. The
live tests now verify pool reuse and lock release in the isolated target. Test clients
set lock/statement timeouts; the application engine sets statement/pool timeouts.
These bound normal waits, but do not prevent a compromised
client holding an idle transaction. Deployment needs reviewed transaction/resource
limits. Later multi-user/organization writers must retain the user-before-organization,
sorted-ID lock order; deadlocks remain possible and must fail safely.

The migrator owns users and can bypass future owner-sensitive RLS. Re-review this
function explicitly at 03.07; it must never become a generic tenant-data access path.
Do not authorize this function today by assuming future RLS makes it safe.

## REVIEW AND VERIFY / DO IT YOURSELF

For continuing developer ownership, explain why advisory locking alone does not block ordinary status
UPDATE, and why the old column grant allowed changing other people's names. Review
the exact function body, owner, path and ACLs. The accepted evidence includes actual runtime mutation denials,
row-lock contention, suspension recheck, commit/rollback/pool-release tests and full
isolated regressions. See the [preparation review](../phase03-03-activation-preparation-review.md)
for exact artifacts and execution approval checklist. No live execution is implied.
