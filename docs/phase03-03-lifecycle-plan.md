# Phase 03.03 identity, account and organization lifecycle plan

**Owner-approved scope clarification, 2026-12-27:** internal 03.03 provisioning/local verification is now formally owner accepted; the original broad design below
is retained as history. HTTP adapters are deferred to 03.08; successful identity
linking and global status-management workflows to separately authorized v0.7 lifecycle
work. Fresh proof/one-use intent/operator authority/audit/owner-continuity requirements
remain mandatory before those features. This deferral does not waive current inactive
account denial, verified ownership, default-deny policies, atomicity or live database
verification. Every human, including owners/admins, needs explicit workspace grants.
See the [current endpoint and scope checkpoint](postgres-host-port-migration.md).

**Status: proposal for owner review, 2026-12-24. CODEX ASSISTED documentation only.**
The owner authorized design and implementation planning in this request. Practical
implementation, migration execution, database privilege changes and later Phase 03
stages remain unauthorized. This document does not change the accepted phase boundary
in AGENTS.md. No public or shared tenant API exposure is authorized.

## 1. Evidence and scope

**Accepted decisions:** retain the monorepo, modular monolith, shared PostgreSQL
`app` schema, synchronous SQLAlchemy/Psycopg, versioned APIs, organization tenancy,
global human identities and explicit workspace grants. Authentication and
authorization remain separate. See [ADRs](adr/0008-organization-saas-model.md),
[architecture](system-architecture.md), [security](security-model.md),
[contracts](api-contracts.md), [database design](database-design.md),
[roadmap](roadmap.md) and [owner policy](../AGENTS.md).

**Verified observations from source inspection, not a fresh database inspection:**

- `VerifiedPrincipal` contains only verified issuer and subject. `/api/v1/auth/me`
  returns those values and performs no account resolution or authorization.
- `User`, `UserIdentity`, `Organization` and `OrganizationMembership` already exist.
  Identity has UNIQUE `(issuer, subject)`; membership has UNIQUE
  `(organization_id, user_id)`; organization slug is globally unique. Email is
  nullable and not unique. Status checks already exist.
- Relationships are view-only. Services must assign foreign keys explicitly.
  UUIDs/timestamps default in PostgreSQL; raw SQL updates must maintain `updated_at`.
- Revision `0001_foundation` explicitly revokes runtime/PUBLIC domain-table access.
  Runtime writes cannot work merely by adding Python services. No RLS implementation
  or database owner-continuity enforcement was found in the inspected foundation.
- Request dependencies close sessions without committing. Services are expected to
  begin transactions before their first query. Existing integration fixtures mostly
  exercise persistence with the migration connection; that cannot prove runtime access.
- The verifier does not enforce access-token type. Discovery reads are byte bounded;
  JWKS fetching is delegated to PyJWT without an adapter byte cap. The existing
  concurrency test covers one client, not a global multi-process refresh budget.
- Existing migration tests assume one revision and ten tables including Alembic.
  The guarded downgrade handles the original nine domain tables only. Any new table
  requires deliberate fixture/guard/inventory changes, preserving fail-closed checks.
- Git status already contained modifications in `.env.example`, `AGENTS.md`, two
  auth test files and several documents, plus an unrelated untracked item. Preserve
  all of them. Root `.env` was neither read nor modified during this review.

**User-reported fact:** 139 automated tests passed including 26 PostgreSQL tests.
**Repository-recorded evidence:** current security/testing/ADR text says 140 including
26 PostgreSQL tests. Neither count was reproduced here; reconcile against the next
authorized complete run, without silently replacing historical evidence.

**Assumptions requiring acceptance:** first-party human registration is allowed for
the configured trusted issuer; organization provisioning is initially local-only;
no default workspace, invitation, billing, organization transfer or owner-management
API is required in this slice. Provider configuration must distinguish human users
from service-account/client-credentials subjects before self-registration is enabled.
General RBAC, workspace access, producer credentials, tenant context/RLS, browser
sessions and audit infrastructure remain future stages, not implicit additions here.

## 2. LEARN FIRST: concepts and design choices

An external identity is the provider's `(issuer, subject)` pair. An internal user is
PipeSentinel's stable account, which may eventually have several explicitly linked
identities. An organization is a tenant; membership connects a user to that tenant.
A verified token identifies the caller but does not establish membership or a role.
OIDC describes issuer/subject stability and warns that other claims such as email do
not have those guarantees [R1]. Apply this to the accepted provider's human-subject
contract; do not assume every arbitrary OAuth access-token subject is an OIDC user.

**Proposal:** keep exact, case-sensitive issuer/subject matching. Do not lowercase,
trim or otherwise rewrite a verified identity. Reject invalid values before writing:
nonblank subject, at most 255 characters, and the provider's approved OIDC subject
format; propose ASCII for this OIDC integration [R1]. A changed issuer or pairwise
subject is a new identity until explicitly linked. Never accept issuer, subject,
user ID, role, status or tenant ownership from a registration body.

Federated SaaS systems use this separation to support multiple login methods without
making profile data authoritative. Email-based merging is simpler but risks account
takeover and conflates people sharing an address. Separate accounts are safer when
proof is unavailable, though support and deliberate linking become necessary.
Local passwords are an alternative with substantial credential/recovery obligations;
they are unnecessary for the accepted OIDC architecture.

Transactions make a set of writes succeed or fail together. Database uniqueness
settles races across processes; a prior SELECT alone cannot prevent duplicates.
PostgreSQL READ COMMITTED plus unique constraints and narrowly scoped row locks is
the proposed starting point [R5, R6]. SERIALIZABLE is an alternative, but requires
whole-transaction retries and does not remove the need for identity constraints.
Process locks cannot protect multiple API processes. SQLAlchemy transaction contexts
provide explicit commit/rollback ownership [R7]. These are standard relational
application techniques; their correctness here requires real PostgreSQL race tests.

## 3. Proposed implementation slices

| Slice | Required behavior and boundary | Measurable exit evidence |
|---|---|---|
| 1. Identity resolution | Accept only `VerifiedPrincipal` at application boundary; exact lookup of identity joined to user; return immutable internal account context; unknown identity is distinct from invalid authentication | Exact match succeeds; different issuer with same subject does not match; altered case does not match; no email lookup |
| 2. Provision account | Explicit registration command creates active user and identity in one transaction; display name is untrusted profile data; email initially null | One identity and one user after first call and all identical retries; no orphan after failure |
| 3. Secure linking | No automatic linking; only server-bound fresh proof of both current account and target identity; no identity reassignment or account merge | Linking unavailable without approved proof adapter; forged/replayed/wrong-account proofs deny; existing target on another user conflicts |
| 4. Account lifecycle | Enforce active/suspended/archived on every account-bound operation; no token-triggered reactivation; no hard deletion or identity removal | Valid tokens for suspended/archived users cannot register again, provision organizations or link |
| 5. Organization provisioning | Active account explicitly creates name/slug; server assigns ID/status; request cannot select an existing tenant or another owner | New organization only; slug conflicts are sanitized; no caller-controlled ownership |
| 6. First membership | Same transaction inserts active owner membership for the resolved caller; no default workspace/grant | Exactly one initial active owner; failure of either insert leaves neither object |
| 7. Transactions/retries | Services own complete transactions; uniqueness, bounded retry and durable organization request identity | Real concurrent sessions converge; commit-response loss retry recovers result; rollback leaves no partial effects |
| 8. Boundaries | Identity module owns all four existing tables; repositories execute explicit queries/flushes without commit; API adapts schemas/errors | No HTTP in services, no generic cross-module writes, no shared concurrent Session |
| 9. Schemas | Explicit Pydantic input/output models with extra fields forbidden and bounded fields | Invalid fields rejected, no silent mass assignment, responses expose only reviewed fields |
| 10. Contracts | Explicit registration/self/create contracts; preserve existing auth/me behavior | OpenAPI and response/error tests agree; GET never provisions |
| 11. Privileges | Exact reviewed table/column grants for this slice; unrelated sensitive tables remain closed | Positive runtime provisioning and negative SQL privilege tests pass |
| 12. Verification | Unit policy tests, contract tests and real PostgreSQL runtime/race tests | Full suite/static/dependency evidence with no silently skipped integration cases |

### Account resolution and registration protocol

**Proposal:** `resolve_account` is read-only and never creates a user. Unknown identity
returns `account_not_provisioned`. Registration is an explicit POST; repeated calls
resolve the same account and do not overwrite its profile or status. Equal email
addresses across different identities may represent distinct accounts. Preventing
duplicate *people* across providers is impossible without a trusted linking workflow;
the guarantee here is one account mapping per verified external identity.

Within a fresh service transaction, resolve identity. If absent, insert user, flush
to obtain its ID, then insert identity and flush. A losing concurrent insertion must
roll back the entire attempted user-plus-identity transaction. Match the exact
issuer/subject unique-constraint failure, then start a new transaction and resolve
the winner. Do not catch every `IntegrityError` as a duplicate or query through an
aborted Session. If the winner rolled back, a bounded retry may attempt registration
again. Proposed maximum is three complete attempts, constrained by existing database
timeouts; exhaustion returns sanitized 503. No network/provider calls inside locks.
Different payloads racing for the same identity do not become profile updates:
the first committed profile wins; subsequent responses return the stored account.

### Account lifecycle and owner continuity

**Proposal:** active -> suspended -> active is reversible only through a separately
approved operator action; active/suspended -> archived is terminal in this slice.
An archived identity remains attached to its user so a new login cannot resurrect it.
Global status applies to all linked identities and organizations. No status from a
token overrides database status. No public status, reactivation or deletion endpoint.
Organization administrators cannot suspend a global account that also belongs to
other organizations. Operator authority is not an organization role.

Existing statuses are sufficient; no status-column migration is proposed. Status
mutations remain disabled until a reviewed operator authority and continuity protocol
exist. Tests may arrange suspended fixtures directly using the isolated migrator.
This is an explicit implementation gate, not a claim that lifecycle management exists.

Design requirement for later authorized status commands: lock affected user rows in
UUID order, then affected organizations in UUID order; all membership/owner writers
must follow the same user-before-organization protocol. Suspension locks the target
user before discovering memberships, preventing compliant writers from attaching a
new owner membership concurrently; it locks every affected organization and recounts
active memberships whose users are active. Reject loss of the last active owner
without transferring ownership implicitly. Owner changes must lock their affected
users then organization and recount under the organization lock. Do not acquire
additional user locks after organization locks. Concurrent suspension of two different
owners serializes on their shared organization. Organization creation also locks and
rechecks the creator user so suspension cannot race the initial owner insertion.

This service protocol is not a database-wide invariant against arbitrary SQL. No
membership UPDATE/DELETE or user-status UPDATE runtime grant is proposed here.
Approved operator SQL still needs the protocol; emergency suspension of a compromised
sole owner needs an explicit future recovery/quarantine decision. Do not weaken the
owner invariant or invent automatic transfers. General owner changes remain later work.

### Secure identity linking: designed, execution blocked

**Proposal:** require an authenticated active account, recent reauthentication of its
existing identity, and fresh authentication of the identity being added. Use an
established provider-mediated flow, binding its response to a server-side, short-lived,
single-use linking intent, target account and current session with state/nonce and
PKCE where applicable. Validate issuer/audience/type/time and provider response before
constructing proof. A proof includes its purpose, initiating user, both identities,
issuance/expiry and one-use intent reference. A signed token alone or its `iat` is
not evidence of recent human reauthentication. Never accept these proof fields as
ordinary client claims. OWASP recommends authenticated existing-account control,
reauthentication and authenticating the identity being added [R2].

The current bearer-only API has neither a session/callback nor this evidence. Therefore
03.03 may implement the denial boundary and unit-test the policy, but **successful
linking must remain unavailable** pending owner-approved proof acquisition design.
A pair of arbitrary bearer tokens is not the selected shortcut. No public linking
endpoint, link-intent table or provider infrastructure is authorized by this plan.
If successful end-to-end linking is required to close 03.03, the phase remains open
until that additional design/scope is approved; denial tests alone cannot satisfy it.

On eventual completion, atomically consume the linking intent and insert the identity
for the resolved active user. Same identity already on that user is an idempotent
result; identity attached elsewhere returns generic conflict, with no owner disclosure.
Unique constraints settle competing links. Do not move identities, merge accounts,
unlink the last identity, or reactivate a suspended account. Proof consumption must
roll back with insertion, and replay after success must not authorize another mutation.
Durable intent consumption needs its own future schema/privilege approval.

### Organization transaction and retry identity

**Proposal:** require `Idempotency-Key` as a UUID for organization POST. Its scope is
the internal user and operation. Reserve it in a new, narrowly owned
`organization_provisioning_requests` table in the same transaction as the organization
and initial membership. Columns: creator_user_id FK, request_key UUID, validated name
(150), slug (100), resulting organization_id FK, created_at; primary key
`(creator_user_id, request_key)`, unique resulting organization_id. No raw tokens or
arbitrary request blobs. The result FK is NOT NULL and non-deferrable: generate the
organization UUID in the application, insert the organization and owner first, then
the completed request row. There is no committed pending state.

Lock/recheck active creator user, look up request key, compare exact canonical name
and slug. Identical replay returns original organization and membership; changed
payload returns 409. A missing key creates organization, owner membership and request
row then commits all three. Creator row locking serializes competing creations by
that user; uniqueness still protects request keys/slugs across all processes. Same
slug with a different request key conflicts, even if the creator is the same. This
avoids treating global slug knowledge as authorization. Different users may reuse a
request key without sharing results. No result if caller is now suspended or the
organization/membership is inactive; return denial and never recreate the tenant.

Retain request rows for this slice (no cleanup/deletion job); document this retry
guarantee and storage growth. Future expiry/retention requires a revised contract.
The stored request is a deduplication record, not an audit system. Comparing reviewed
typed fields avoids adding a hashing/canonical-JSON dependency. An alternative is
using immutable slug as retry identity, but it confuses name conflicts and retries;
another is a general idempotency framework, which is unnecessary for one command.

## 4. API and schema proposal

All new routes remain unmounted by default until local-only review; integration tests
can enable them in-process. A later enablement must reject non-development settings,
document loopback binding and remain unavailable in shared deployments until the
authorization/isolation gates pass. A feature flag alone is not network isolation.
No new organization list/read/update, membership, transfer or tenant-data routes.

| Contract | Input | Result |
|---|---|---|
| Existing `GET /api/v1/auth/me` | Bearer | Keep issuer/subject response and existing 401/503 semantics; external identity only, even when internal account is suspended |
| Proposed `POST /api/v1/accounts/me` | Bearer + `AccountProvisionRequest` | 201 new account, 200 resolved existing account; no profile overwrite |
| Proposed `GET /api/v1/accounts/me` | Bearer | 200 active `AccountResponse`; 403 `account_not_provisioned` or `account_unavailable`; no write |
| Proposed `POST /api/v1/organizations` | Bearer + active internal account + UUID `Idempotency-Key` + `OrganizationCreateRequest` | 201 committed creation, 200 identical replay, `OrganizationProvisionResponse`; ownership always caller-derived |
| Linking/status/owner mutation | No mounted route | Deny boundary only until corresponding explicit approval/proof/authority gates pass |

Schema requirements (Pydantic already installed; do not add dependencies):

- Inputs use `extra='forbid'`, strict string types and explicit length constraints;
  do not silently coerce numbers, discard extra authorization fields or mass-assign
  ORM attributes. `AccountProvisionRequest`: only `display_name`, trim surrounding
  profile whitespace, length 1..150 after trimming; reject control characters.
- `OrganizationCreateRequest`: `name` as above (1..150), `slug` length 1..100 matching
  `^[a-z0-9]+(-[a-z0-9]+)*$`, reject rather than auto-rewrite slug. No contact email
  input initially. This intentionally avoids optional email-validation dependencies.
- `AccountResponse`: UUID `id`, display_name, literal `active` status, UTC-aware
  created_at/updated_at. No email, raw claims, identities or memberships in this slice.
- `OrganizationProvisionResponse`: nested organization UUID/name/slug/active status,
  timestamps, and initial membership UUID/user_id/organization_id/role=`owner`/
  status=`active`. Construct explicitly; never serialize ORM `__dict__` or relationships.
- Response schemas are separate from input schemas and never accepted as commands.
  JSON timestamps use UTC offsets; tests fix serialization expectations. Request UUIDs
  are correlation/deduplication inputs, not ownership evidence.
- New lifecycle bodies capped at proposed 8 KiB; reject 413 before expensive parsing,
  including streaming/chunked bodies, without trusting Content-Length alone. Add no
  general rate-limit dependency; public provisioning remains blocked until quota and
  shared abuse-control decisions are implemented. Pydantic configuration describes
  validation mechanics, not an authorization mechanism [R8].

Errors retain `{"detail":{"code":"...","message":"..."}}`. Add safe field
errors only if useful; never include raw Pydantic `input` values, bearer values,
headers, claims, SQL or constraint/provider internals. 401 `authentication_required`
or `authentication_failed` with Bearer challenge; 403 `account_not_provisioned`,
`account_unavailable`, `lifecycle_action_denied`; 409 `organization_conflict`,
`idempotency_conflict` or eventual `identity_link_conflict`; 422
`validation_failed` for invalid/missing fields/key; 413 `request_too_large`; 503
`authentication_unavailable` or `lifecycle_unavailable` for infrastructure/bounded
retry exhaustion. No cross-account lookup endpoint. Log only safe event category and
request correlation; a future consistent request-ID error extension is a separate
contract decision, not silently appended to the existing auth response.

## 5. Repository/service boundaries and changed-file proposal

Proposed dependency direction:

```mermaid
flowchart LR
    Token[Bearer verification] --> Principal[VerifiedPrincipal]
    Routes[Lifecycle API schemas] --> Service[Identity lifecycle services]
    Principal --> Service
    Service --> Repo[Identity repositories]
    Repo --> DB[(PostgreSQL)]
    Service --> Result[Explicit account or creation result]
```

Services accept a verified principal and command values; resolve internal user ID
themselves. Repositories accept explicit identity/account scope and do not expose an
unscoped list-all helper. Global identity lookup is a deliberate pre-tenant operation,
not a missing tenant predicate. Organization creation is the narrow bootstrap operation
that establishes a tenant; later access still requires separately verified membership
and action scope. Other modules obtain account/tenant context through public services,
not direct identity-table writes. No dependency injection query may autobegin before
the service's explicit `session.begin()`.

| Proposed file | Purpose; creation/modification only after owner attempt/authorization |
|---|---|
| `docs/phase03-03-lifecycle-plan.md` | This proposal; only file added in this review |
| `docs/adr/0009-identity-lifecycle.md` | Proposed ADR for explicit provisioning, linking gate, durable organization retries and privilege tradeoff |
| `backend/src/pipesentinel/identity/repository.py` | Focused identity/user/organization/membership/request persistence and lock operations; flush, no commits |
| `backend/src/pipesentinel/identity/services.py` | Account resolution/provisioning and organization creation transactions |
| `backend/src/pipesentinel/identity/lifecycle.py` | Internal immutable results, status rules and proof-required linking boundary; no fabricated proof issuer |
| `backend/src/pipesentinel/identity/errors.py` | Sanitized lifecycle errors distinct from authentication errors |
| `backend/src/pipesentinel/identity/schemas.py` | Pydantic request/response/error models |
| `backend/src/pipesentinel/api/lifecycle.py` | Thin synchronous routes, safe validation errors and local registration gate |
| `backend/src/pipesentinel/api/dependencies.py`, `api/main.py`, `platform/config.py` | Compose services/router/gate; preserve health/auth contracts and session ownership |
| `backend/src/pipesentinel/identity/models.py`, `platform/database/models.py` | Add only approved organization request mapping/export; reuse existing four models |
| `backend/migrations/versions/0002_organization_provisioning_requests.py`, corresponding reviewed SQL artifact | Add request table/constraints and close its PUBLIC/runtime defaults; never rewrite applied 0001 |
| `infra/docker/postgres/phase03_03_privileges.sql` | Exact isolated-database grant proposal with preflight and expected ACL matrix; not executed automatically |
| `backend/tests/test_identity_lifecycle.py`, `test_lifecycle_api.py` | Policy/schema/contracts and negative cases |
| `backend/tests/integration/test_identity_lifecycle.py`, shared guarded integration fixtures | Real runtime services, fresh-session persistence, concurrency, rollback and privileges |
| `backend/tests/test_migrations.py`, `integration/test_postgres.py` | Support reviewed new revision/table/ACL state without removing original historical migration checks |
| `docs/api-contracts.md`, `database-design.md`, `security-model.md`, `testing-strategy.md`, `development-status.md`, `roadmap.md` | Reconcile only accepted design and later actually verified behavior; preserve owner edits |
| `.env.example` | Optional placeholder-only local gate documentation, if approved; root `.env` untouched |

No proposed change to dependency manifest/lock, Python installation, Docker resources,
registry/integration models, workspace grants or provider infrastructure. Avoid a new
repository framework, async driver or dependency merely to organize four services.

## 6. Migration and least-privilege approval packet

**Explicit approval required before writing/executing practical migration or privilege
changes.** Proposed new table is additive, but still changes schema. Confirm its exact
columns/FKs/indexes, generated SQL and migration guard updates before execution.
No database operations were performed for this document.

Proposed runtime ACL for the existing `pipesentinel_app`, limited to the explicitly
approved database's `app` schema (CONNECT/USAGE already recorded, reverify first):

| Table | Proposed runtime access | Explicit exclusions |
|---|---|---|
| users | SELECT id/display_name/status/created_at/updated_at; INSERT display_name; UPDATE(display_name) solely to permit row locking | No email SELECT, status/ID INSERT, status/ID UPDATE or DELETE |
| user_identities | SELECT user_id/issuer/subject; INSERT user_id/issuer/subject | No UPDATE/reassignment, DELETE or arbitrary ID INSERT |
| organizations | SELECT id/name/slug/status/created_at/updated_at; INSERT id/name/slug | No contact_email SELECT, status INSERT, UPDATE or DELETE |
| organization_memberships | SELECT id/organization_id/user_id/role/status/created_at/updated_at; INSERT organization_id/user_id/role | No status/ID INSERT, UPDATE/demotion/revocation or DELETE |
| organization_provisioning_requests | SELECT creator_user_id/request_key/name/slug/organization_id/created_at; INSERT creator_user_id/request_key/name/slug/organization_id | No UPDATE or DELETE |

`SELECT FOR UPDATE` needs UPDATE privilege on at least one column [R6]. Recommend
**FOR UPDATE plus UPDATE(display_name)** only if this lock-based protocol is accepted.
That grant permits actual display-name updates through SQL, even though the service
exposes no profile-update route; it must not be described as a lock-only database
capability. Test the actual SQLAlchemy statement against that exact ACL. A shared
row lock also blocks status updates but does not serialize same-user creations,
so it is insufficient for the selected creation protocol. Broader owner/status
commands need a separate privilege proposal and cannot use this grant.

Returning ORM entities may implicitly SELECT/RETURNING ungranted columns. Use explicit
column projections/RETURNING lists and exclude email/contact fields; test with runtime
credentials. Server UUID defaults avoid sequence grants. The organizations ID INSERT
privilege is for the application-generated UUID used by atomic request persistence,
never a body field. No grants to workspace/pipeline/producer/version tables, no ALL
TABLES, PUBLIC grants, DELETE, CREATE, role membership, owner change or BYPASSRLS.

**Security limitation:** column grants limit database capabilities, not row ownership.
The runtime can read global identity mappings and insert an owner role through SQL;
therefore it is not safe against a compromised runtime connection or arbitrary SQL.
Application checks plus the current local-only boundary are necessary; this does not
claim narrow row-level authorization or satisfy later RLS gates. A constrained lookup/
provisioning SQL function with fixed search_path and reviewed execution permissions is
an alternative before shared use, but adds privileged database code and requires a
separate ADR/review. Do not introduce SECURITY DEFINER casually or reuse migration
credentials in the API.

Development future-table default SELECT/INSERT/UPDATE grants remain an open risk.
The new migration must revoke inherited table access on its own new objects before
approved column grants; review defaults for the migrator and `app` schema in each
target. Remediation of those existing development defaults needs a separate exact
ALTER DEFAULT PRIVILEGES approval. No global ACL cleanup is proposed [R9].

Execution request, when the concrete owner-written artifacts are reviewed: first
approve only `pipesentinel_test`, existing migrator/runtime roles, loopback endpoint
and exact revision/ACL scripts; verify actual database/user/owners/flags, current
revision, unexpected objects/data and migration-role access. Stop on mismatch. Apply
the additive revision and exact grants there, then verify using runtime credentials.
A later non-destructive development upgrade/grant step requires separate confirmation
of its target and reviewed evidence. No container change, database recreation,
credential edit, development downgrade or broad grant is included.

## 7. Security decisions and unresolved risks

**Proposals:** exact issuer/subject resolution; explicit provisioning; server-derived
ownership; immutable identity associations; no email linking; active-account checks;
atomic owner creation; durable retries; default-disabled local lifecycle routes;
no ordinary runtime status or ownership mutation. These need owner acceptance.

Phase 03.02 residual gates must stay visible:

- Decide one configured, provider-compatible access-token profile. For RFC 9068
  providers enforce its access-token typing/validation requirements; do not assume
  every provider emits that profile. Other providers need an explicit disjoint
  validation rule. Test valid access token, ID token, missing/wrong marker and
  audience overlap. JWT BCP recommends mutually exclusive validation rules to prevent
  cross-token confusion [R3, R4]. Do not treat a generic `JWT` header as sufficient.
- Bound JWKS response bytes during reading, including chunked/absent-length responses,
  key count and parsing work; preserve timeout/TLS/redirect trust rules and cache
  rotation behavior. Proposed cap 1,000,000 bytes and 100 keys needs provider review.
  Oversize/malformed trusted-provider responses must fail closed with sanitized
  availability errors and no partial cache replacement. Review redirects on the
  actual delegated JWKS fetch path, not only discovery. Keep per-process refresh
  limits; global multi-process refresh budget, egress limits and outage behavior
  remain unresolved. A one-client test is insufficient evidence for global behavior.
- Verify server/proxy/tracing logs and errors redact Authorization, linking artifacts
  and database URLs in the actual deployment. Application tests cannot prove proxy
  behavior. No provider deployment or logging infrastructure change is authorized.

These are follow-up proposals, not repairs performed here. Owner approval must name
any Phase 03.02 hardening implementation added to 03.03. Before locally enabling
mutation routes, require token-type/human-subject policy and JWKS bound decisions;
before shared use, require all residual gates plus authorization/isolation and audit.

Other open gates: successful linking proof adapter and durable one-use intent; operator
status authority; last-owner emergency recovery; database row-level privilege design;
audit actor/reason/retention; provisioning quotas and global resource bounds. No
automatic email sync, account merge, ownership transfer or recovery bypass. A valid
bearer token remains replayable until expiry under current authentication semantics.

## 8. Verification and measurable acceptance

**REVIEW AND VERIFY:** owner submits code plus command/output evidence after each
authorized independent attempt. No new test execution is claimed in this review.

| Area | Required cases and success condition |
|---|---|
| Verified identity | Valid configured human principal resolves; invalid/expired/wrong issuer/audience tokens rejected before any write; empty/oversized/nonapproved subject rejected; exact case maintained; same subject on another issuer is distinct |
| Duplicate prevention | Sequential retries and at least eight barrier-coordinated requests on separate PostgreSQL sessions yield one identity/user with no orphan users; same email does not merge; winner rollback allows one eventual valid account |
| Transaction rollback | Inject failure after user insertion, after organization insertion, after owner insertion and before commit; fresh connection sees zero partial records; integrity failure leaves a reusable clean session after rollback |
| Account status | Suspended/archived identity cannot reprovision/reactivate or create org; existing auth/me remains external-identity-only; status rechecked under creation lock; suspension/create interleavings preserve agreed continuity |
| Linking | No body/email/user-ID linking; missing, stale, wrong-purpose, wrong-user or replayed evidence denies; target attached elsewhere cannot move; no mounted successful route until proof acquisition/consumption tests exist |
| Organization ownership | Exactly one initial active membership for creator; no owner field accepted; owner membership FK failure rolls back org/request; no workspace grant created; another user's request key cannot expose an organization |
| Idempotency | Same creator/key/payload returns same IDs after lost response; changed name/slug returns 409; eight concurrent same-key calls give one org/owner/request; same slug/different keys or users produces one winner and safe conflicts; retry after rolled-back creation succeeds |
| Owner continuity | If status mutation is later approved: concurrent two-owner suspension, last-owner suspension, membership change and organization creation never commit an active org without an active owner; otherwise status mutation remains disabled and this gate is explicitly open |
| API/schema | Extra user/organization/status/role/issuer fields rejected; strict types, lengths, slug, empty/control names, UUID key, 8 KiB streamed limit; sanitized 401/403/409/413/422/503; exact OpenAPI fields; disabled routes absent; nonlocal enablement rejected |
| Privileges | Run services as runtime, not migrator; positive narrow projections/inserts/locks work; denied status/identity/owner UPDATE, DELETE, ungranted-column read, unrelated-table access and CREATE; check table/column/default/PUBLIC ACLs, flags, memberships and owners; no secrets in logs |
| Migration | Reviewed additive SQL; original 0001 artifact unchanged; inventory/metadata and guard tests include new table; inherited grants closed; no production/dev downgrade; unsafe/nonempty target stops destructive roundtrip |
| Regression | Complete pytest including all PostgreSQL cases, Ruff lint/format, mypy, installed dependency consistency and offline lock check; all pass or record failures as blockers, not acceptance |

Concurrency tests need independent connections and committed fixture data visible to
all participants, bounded barriers/timeouts, deterministic fault points and fresh
post-commit reads. An outer rollback fixture hides uncommitted rows from other sessions;
do not mistake such a test for a race test. Cleanup is restricted to tracked synthetic
records in the exact approved disposable target, through an owner-reviewed test path.
Never add runtime DELETE for cleanup. Share one guarded integration harness; don't
weaken inventories/consent or run migration roundtrips concurrently with race tests.
Existing closed-runtime tests should retain 0001 coverage and add the new exact ACL
matrix at head, rather than globally removing deny assertions.

Future owner commands from `backend`, only after relevant implementation and explicit
test-database/migration/ACL execution approval:

```text
.venv\Scripts\python.exe scripts/run_postgres_tests.py --database pipesentinel_test --allow-schema-changes pipesentinel_test -- -q -p no:cacheprovider --basetemp=.pytest-tmp-phase03-03 --tb=short
.venv\Scripts\python.exe -m ruff check src tests migrations scripts
.venv\Scripts\python.exe -m ruff format --check src tests migrations scripts
.venv\Scripts\python.exe -m mypy src migrations scripts
uv pip check
uv lock --check --offline
git diff --check
```

Use the existing isolated runner, not bare pytest with integration skips. It invokes
migrations, so the command is a proposal, not permission to run now. Dependency checks
verify consistency, not absence of vulnerabilities; record security advisories review
separately. Do not sync, upgrade, install packages or rewrite the lock on a failed
check without reviewing the cause. Existing dependency set should suffice; any added
package requires purpose, alternatives, exact isolated resolution/smoke evidence and
explicit approval. Record actual versions, counts, skips/warnings and exact commands.

## 9. Owner implementation sequence

**DO IT YOURSELF — current task is design review only.** First independently draw the
identity/account/membership boundary, write expected status/error behavior, and walk
through two concurrent registrations and a lost organization-creation response. Submit
your explanation and approve/revise this design before any practical implementation.

After design acceptance, authorize one practical slice at a time:

1. Write the proposed ADR and identity/status/action table. Deliver a case matrix
   covering all 12 slices, with successful linking/status mutation explicitly gated.
2. Independently implement pure resolution/status policy and unit tests using existing
   models; no API mounting or DB grant execution. Pass exact-identity and suspended
   policy tests; submit for review.
3. Implement account transaction/repository logic and targeted tests. Demonstrate the
   whole-transaction duplicate recovery on paper before real DB execution approval.
4. Draft the additive request-table model/migration and column privilege SQL. Submit
   generated SQL, lock behavior and guards for review. Obtain separate exact execution
   approval before test database DDL/grants; no dev execution implied.
5. Implement atomic organization/request/owner service and runtime PostgreSQL tests.
   Prove eight-way races, fault rollback, response-loss replay and ACL denials.
6. Implement strict schemas and disabled local API integration; preserve auth/me.
   Complete schema/error/body-limit tests. Separately resolve approved authentication
   residual hardening before enabling local mutation routes.
7. Demonstrate fail-closed linking and lifecycle gates. If successful linking or status
   commands are required now, stop for their concrete authority/proof/migration scope
   approval; do not start browser/session or broader RBAC stages implicitly.
8. Run approved full verification, reconcile docs to actual behavior, present evidence
   and remaining gates for owner acceptance. Stop before later Phase 03 stages.

**GUIDED SUPPORT:** when requested, start with a concept hint, then a focused diagnostic,
then pseudocode/small example. A complete implementation needs an explicit request.
No implementation files or operational changes will be made during the independent
attempt waiting period [owner policy](../AGENTS.md).

## 10. INTERVIEW READY knowledge guide

Explain in your own words, including an alternative and a failing test for each:

1. Why issuer plus subject identifies an external identity; why verified email still
   cannot authorize merging; what happens when issuer or pairwise subject changes.
2. Authentication versus internal account availability versus organization/workspace
   authorization; why UUIDs and caller-supplied tenant IDs do not prove permission.
3. Why a SELECT-before-INSERT race exists; what a unique index guarantees; why rolling
   back only the identity insert can leave an orphan user.
4. Transaction commit versus HTTP response delivery; how request-key scope and stored
   typed fields recover a response loss without making slug possession authoritative.
5. Row locks versus process locks; shared versus exclusive locks; why lock order,
   database timeouts and bounded retry matter across several processes.
6. Why a row CHECK cannot count active owners across users/memberships; demonstrate
   two simultaneous suspensions and the user-before-organization lock order.
7. Why a valid bearer token or recent `iat` does not prove fresh control for linking;
   explain binding, one-use evidence, expiry, rollback and anti-replay behavior.
8. Why column grants and ORM relationships do not provide tenant isolation; how runtime
   tests differ from migrator tests and what a privileged lookup alternative costs.
9. Why explicit Pydantic schemas prevent mass assignment but cannot grant permission;
   why default validation errors and ORM serialization can leak unwanted data.
10. Why 140 or 139 passing tests cannot establish production readiness; what real race,
    runtime permission, token-type, JWKS and deployment-log tests still need to prove.

## 11. Proposed conventional commits

These are separate reviewable commits for the owner to make only after approval and
the relevant evidence. No commit or push is executed automatically; exclude unrelated
owner changes and do not stage all files blindly.

1. `docs(identity): define account and organization lifecycle design`
2. `feat(identity): resolve and provision accounts from verified principals`
3. `feat(db): add organization provisioning request records` (reviewed additive revision)
4. `chore(db): define scoped lifecycle runtime privileges` (scripts, not proof of execution)
5. `feat(identity): provision organizations with atomic initial ownership`
6. `feat(api): add gated lifecycle contracts and sanitized errors`
7. `test(identity): verify provisioning races rollback and runtime privileges`
8. `docs(identity): record lifecycle verification and remaining security gates`

Keep behavior-focused unit tests with their feature commits; the dedicated test commit
adds cross-slice integration/security evidence. Token-verifier/JWKS hardening, if
explicitly approved, belongs in separate meaningful `fix(auth): ...` commits with
focused tests. Do not label unavailable linking or operator mutation as implemented.

## 12. References and review limits

Official/maintainer documentation reviewed **2026-12-24**. These references describe
upstream concepts; they do not verify PipeSentinel's integration. SQLAlchemy 2.0 docs
describe transaction concepts; confirm exact installed-version APIs during owner
implementation because the project manifest currently targets 2.1. Latest Pydantic
documentation similarly requires confirmation against the locked environment.

- R1: [OpenID Connect Core, sections 2, 5.7 and 8](https://openid.net/specs/openid-connect-core-1_0.html#ClaimStability): identity stability, mutable profile claims and pairwise subjects.
- R2: [OWASP Authentication Cheat Sheet, secure federated account linking](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#secure-federated-account-linking): existing-account control and fresh target authentication.
- R3: [RFC 8725, sections 3.11–3.12](https://www.rfc-editor.org/rfc/rfc8725.html#section-3.11): explicit typing and distinct validation rules.
- R4: [RFC 9068, sections 2.1 and 4](https://www.rfc-editor.org/rfc/rfc9068.html#section-4): JWT access-token profile validation.
- R5: [PostgreSQL 18 transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html): concurrency and transaction retries.
- R6: [PostgreSQL 18 locking](https://www.postgresql.org/docs/18/explicit-locking.html) and [SELECT locking clauses](https://www.postgresql.org/docs/18/sql-select.html): row lock behavior and privileges.
- R7: [SQLAlchemy transaction management](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html): explicit transaction/savepoint contexts.
- R8: [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/): explicit model fields and extra-input handling.
- R9: [PostgreSQL 18 privileges](https://www.postgresql.org/docs/18/ddl-priv.html) and [default privileges](https://www.postgresql.org/docs/18/sql-alterdefaultprivileges.html): table/column capability and future-object ACLs.

**Review outcome:** this file is a proposal. No Python source, migration, grant,
dependency, credential or runtime setting changed. No pytest/Ruff/mypy/dependency
checks or live database checks were run for implementation. Documentation validation
is reported separately in the response. Next action is owner design review and the
independent explanation task; practical work waits for explicit slice authorization.
