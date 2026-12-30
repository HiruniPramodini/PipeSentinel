PipeSentinel Database Design

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.

**Owner-approved 03.04 design, 2026-12-28:** [P1–P8](phase03-04-authorization-matrix.md) are accepted. Earlier owner/admin “manage non-owner members” wording is superseded: only owners may assign/remove administrator roles or mutate an existing administrator membership; admins manage current ordinary members only. Implementation is authorized for assessment and trusted resolution only, without new writers, directory output, routes, migrations or grants. Phase 03.04.1–03.04.7 are formally owner accepted within the assessment-only scope on 2026-12-28.

**Formal scoped acceptance, 2026-12-27:** the owner accepted [Phase 03.03](phase03-03-acceptance-review.md) based on preserved-cluster/volume recovery from 55432 to 15432, the reviewed test-only receipt/function migration and grants, 78 PostgreSQL passes and 353 full-suite passes with zero skips and passing static checks. This did not accept all Phase 03, production authentication/authorization or tenant isolation. At that checkpoint, the 03.04 matrix was still pending; it was later approved and scoped accepted on 2026-12-28 as recorded above. Historical evidence below retains its original scope/counts.

**2026-12-27 review gate:** [Activation preparation review](phase03-03-activation-preparation-review.md) records historical preparation authorization, the resolved workspace-policy conflict and deferred lifecycle scope. The owner has since confirmed explicit workspace grants for every human and deferred lifecycle adapters/linking/status work; see the [port-migration checkpoint](postgres-host-port-migration.md#accepted-owner-decisions). That preparation history does not authorize additional execution or later phases.
Phase: 02.10 — Tenant ownership and authorization design
Status: historical Phase 02 nine-table foundation verified at 0001_foundation; the owner-accepted 03.03 isolated test schema is now at 0002_org_provisioning with ten domain tables and the constrained actor-lock function. No development upgrade was included. The owner-approved workspace policy and assessment-only backend service are implemented; PostgreSQL integration remains unverified, and the exact additional SELECT scope below is not applied. RLS remains unimplemented. See [Phase 02 review](phase02-review.md).
1. Architecture and conventions
PipeSentinel is a batch-first, modular-monolith B2B platform for data and ML pipeline reliability, with a future hosted SaaS deployment. The initial database uses PostgreSQL, a shared database and shared app schema, organization-based ownership, synchronous SQLAlchemy/Psycopg access, and Alembic migrations.
- organization_id is the canonical tenant identifier. A workspace belongs to exactly one organization.
- Use UUID primary keys, snake_case names, named constraints, and TIMESTAMPTZ timestamps. Present timestamps in UTC.
- In the tables below, PK means primary key, NN means NOT NULL, and FK means foreign key. Unmarked nullable fields are explicitly marked NULL.
- Each UUID PK has server default gen_random_uuid(); every created_at and updated_at has default NOW(). Application updates must explicitly maintain updated_at.
- All foreign keys use ON DELETE RESTRICT initially. Ownership IDs are immutable through normal application operations.
- Nonblank names and identifiers are required; slugs are lowercase URL-safe strings. Enforce approved formats and allowed values through validation and appropriate database CHECK constraints.
- Unique constraints and composite references must be declared in the actual schema, not merely documented.
2. Organizations
One row represents one customer organization (tenant).
Column	Data type	Constraints / default	Description
id	UUID	PK	Organization identifier
name	VARCHAR(150)	NN	Organization name
slug	VARCHAR(100)	NN, UNIQUE	URL-friendly identifier
contact_email	VARCHAR(254)	NULL	Optional business contact
status	VARCHAR(20)	NN, active	Lifecycle
created_at	TIMESTAMPTZ	NN	Creation time
updated_at	TIMESTAMPTZ	NN	Modification time
- CHECK: status in active, suspended, archived.
- Contact email is optional and need not be unique: multiple organizations may use a shared contact address. It grants no access.
- One organization has many workspaces and memberships. Suspension denies normal access; hard deletion requires a reviewed maintenance workflow.
3. Users
Global human accounts, independent of organizations.
Column	Data type	Constraints / default	Description
id	UUID	PK	Internal user
email	VARCHAR(254)	NULL	Contact email
display_name	VARCHAR(150)	NN	Display name
status	VARCHAR(20)	NN, active	Account lifecycle
created_at	TIMESTAMPTZ	NN	Creation time
updated_at	TIMESTAMPTZ	NN	Modification time
- CHECK: status in active, suspended, archived.
- No global organization role or local password field. Email is not the authoritative identity or a membership grant.
4. User identities
Maps a verified external OIDC identity to an internal user.
Column	Data type	Constraints	Description
id	UUID	PK	Identity ID
user_id	UUID	NN, FK	Internal user
issuer	TEXT	NN	Verified identity provider issuer
subject	VARCHAR(255)	NN	Provider subject
created_at	TIMESTAMPTZ	NN	Creation time
- FK (user_id) → users(id).
- UNIQUE (issuer, subject).
- Identity linking requires a verified workflow, not an email match. No provider tokens or passwords stored here.
5. Organization memberships
Junction table connecting users and organizations.
Column	Data type	Constraints / default	Description
id	UUID	PK	Membership ID
organization_id	UUID	NN, FK	Tenant
user_id	UUID	NN, FK	User
role	VARCHAR(20)	NN	owner, admin, member
status	VARCHAR(20)	NN, active	active, suspended, revoked
created_at	TIMESTAMPTZ	NN	Creation time
updated_at	TIMESTAMPTZ	NN	Modification time
- FK (organization_id) → organizations(id); FK (user_id) → users(id).
- UNIQUE (organization_id, user_id); UNIQUE (organization_id, id).
- CHECK role and status against the listed values.
- An organization must retain at least one active owner with an active user account. Enforce under concurrent changes using a reviewed transactional protocol (including user suspension and owner demotion); do not rely on a row CHECK alone.
- Revocation overrides all workspace grants.
6. Workspaces
Organization-owned operational groups, such as production or ML.
Column	Data type	Constraints / default	Description
id	UUID	PK	Workspace ID
organization_id	UUID	NN, FK	Owning organization
name	VARCHAR(100)	NN	Display name
slug	VARCHAR(100)	NN	URL-friendly identifier
description	TEXT	NULL	Optional description
is_active	BOOLEAN	NN, TRUE	Operational status
created_at	TIMESTAMPTZ	NN	Creation time
updated_at	TIMESTAMPTZ	NN	Modification time
- FK (organization_id) → organizations(id).
- UNIQUE (organization_id, slug); UNIQUE (organization_id, id).
- Workspaces cannot transfer between organizations in v0.1.
7. Workspace memberships
Explicit workspace grants for every human, including organization owners and administrators.
Column	Data type	Constraints / default	Description
id	UUID	PK	Grant ID
organization_id	UUID	NN	Tenant
workspace_id	UUID	NN	Workspace
organization_membership_id	UUID	NN	Membership
role	VARCHAR(20)	NN	operator, viewer
status	VARCHAR(20)	NN, active	active, revoked
created_at	TIMESTAMPTZ	NN	Creation time
updated_at	TIMESTAMPTZ	NN	Modification time
- Composite FK (organization_id, workspace_id) → workspaces(organization_id, id).
- Composite FK (organization_id, organization_membership_id) → organization_memberships(organization_id, id).
- UNIQUE (workspace_id, organization_membership_id).
- CHECK role and status against the listed values.
- All applicable user, organization, membership, workspace and grant statuses must permit an action. Owners/admins have action-specific organization-management permissions. Pipeline and incident access requires explicit workspace grants for every human, including owners/admins.
8. Pipelines
Registered external pipeline identities; execution details are separate.
Column	Data type	Constraints / default	Description
id	UUID	PK	Internal pipeline ID
organization_id	UUID	NN	Tenant
workspace_id	UUID	NN	Workspace
external_id	VARCHAR(255)	NN	External pipeline identifier
name	VARCHAR(150)	NN	Display name
slug	VARCHAR(150)	NN	URL-friendly identifier
pipeline_type	VARCHAR(20)	NN	data, ml
description	TEXT	NULL	Optional description
is_active	BOOLEAN	NN, TRUE	Monitoring enabled
created_at	TIMESTAMPTZ	NN	Creation time
updated_at	TIMESTAMPTZ	NN	Modification time
- Composite FK (organization_id, workspace_id) → workspaces(organization_id, id).
- UNIQUE (organization_id, workspace_id, external_id).
- UNIQUE (organization_id, workspace_id, slug).
- UNIQUE (organization_id, workspace_id, id).
- CHECK pipeline_type IN ('data', 'ml').
- External ID namespace is the workspace initially; future producer-source namespaces require a contract review.
9. Producer credentials
Machine authentication; separate from human identities.
Column	Data type	Constraints / default	Description
id	UUID	PK	Credential ID
organization_id	UUID	NN	Tenant
workspace_id	UUID	NN	Workspace
name	VARCHAR(100)	NN	Display name
public_key_id	VARCHAR(64)	NN, UNIQUE	Public lookup identifier
secret_verifier	BYTEA	NN	Non-recoverable verifier
verifier_version	SMALLINT	NN	Verification scheme version
status	VARCHAR(20)	NN, active	active, revoked
expires_at	TIMESTAMPTZ	NN	Expiry
revoked_at	TIMESTAMPTZ	NULL	Revocation time
last_used_at	TIMESTAMPTZ	NULL	Last recorded use
created_at	TIMESTAMPTZ	NN	Creation time
updated_at	TIMESTAMPTZ	NN	Modification time
- Composite FK (organization_id, workspace_id) → workspaces(organization_id, id).
- UNIQUE (organization_id, workspace_id, id).
- CHECK verifier_version > 0; expires_at > created_at.
- CHECK status IN ('active', 'revoked'); active requires revoked_at IS NULL, revoked requires revoked_at IS NOT NULL.
- High-entropy secrets are disclosed once; no plaintext storage or logging. Verify with a separately reviewed credential mechanism and constant-time comparison as applicable. Keep verifier data out of normal API responses; use narrowly scoped verification access.
- Expiry is evaluated at authentication. Rotate by issuing a replacement and revoking the old key. Revocation denies subsequent ingestion; previously accepted work may proceed under worker authorization. Define the concurrency/propagation boundary before deployment.
10. Producer credential scopes
Junction table authorizing a credential for specific pipelines in the same workspace.
Column	Data type	Constraints / default	Description
id	UUID	PK	Scope ID
organization_id	UUID	NN	Tenant
workspace_id	UUID	NN	Workspace
credential_id	UUID	NN	Credential
pipeline_id	UUID	NN	Pipeline
permission	VARCHAR(50)	NN	observations:write
status	VARCHAR(20)	NN, active	active, revoked
created_at	TIMESTAMPTZ	NN	Creation time
updated_at	TIMESTAMPTZ	NN	Modification time
- Composite FK (organization_id, workspace_id, credential_id) → producer_credentials(organization_id, workspace_id, id).
- Composite FK (organization_id, workspace_id, pipeline_id) → pipelines(organization_id, workspace_id, id).
- UNIQUE (credential_id, pipeline_id, permission).
- CHECK permission IN ('observations:write'); status IN ('active', 'revoked').
- Scope changes are authorized and audited. Missing/inactive grants deny access; revoked credentials, suspended tenants and inactive workspaces/pipelines cannot ingest.
11. Relationships
```mermaid
erDiagram
    ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERSHIPS : owns
    USERS ||--o{ ORGANIZATION_MEMBERSHIPS : joins
    USERS ||--o{ USER_IDENTITIES : maps
    ORGANIZATIONS ||--o{ WORKSPACES : owns
    ORGANIZATION_MEMBERSHIPS ||--o{ WORKSPACE_MEMBERSHIPS : receives
    WORKSPACES ||--o{ WORKSPACE_MEMBERSHIPS : grants
    WORKSPACES ||--o{ PIPELINES : contains
    WORKSPACES ||--o{ PRODUCER_CREDENTIALS : owns
    PRODUCER_CREDENTIALS ||--o{ PRODUCER_CREDENTIAL_SCOPES : has
    PIPELINES ||--o{ PRODUCER_CREDENTIAL_SCOPES : permits
```
12. Authorization and isolation
Action	Owner	Admin	Operator	Viewer	Producer
Transfer ownership / manage owners	Yes	No	No	No	No
Manage ordinary member targets	Yes	Yes	No	No	No
Manage administrator roles/targets	Yes	No	No	No	No
Create workspaces	Yes	Yes	No	No	No
Manage pipelines	Workspace operator grant	Workspace operator grant	Scoped	No	No
View monitoring results	Workspace grant	Workspace grant	Scoped	Scoped	No
Manage incidents (future)	Workspace operator grant	Workspace operator grant	Scoped	No	No
Manage producer credentials	Yes	Yes	No	No	No
Submit observations	No	No	No	No	Scoped
No human, including an owner/admin, has pipeline/incident access without the applicable workspace grant. Platform administrative access is separate from customer roles.

Proposed persistence contract:
- Verify human identity or producer credential; resolve trusted tenant and workspace scope.
- Check action permissions and resource ownership; request identifiers are selectors, not authorization.
- Establish transaction-local tenant context on every new tenant transaction and scope queries.
- Implement and verify deny-by-default RLS policies with read/write checks, restricted runtime roles, composite constraints and workspace authorization. RLS is defense in depth, not a substitute for application authorization.
- Review separate narrow access paths for global identity/credential lookup, bootstrap and worker job discovery; do not grant unrestricted evidence access for convenience.
- Roll back or commit, release connections, and test context isolation across reused connections.
- Separate migration roles from runtime. Review existing default grants; restrict credential verifiers and audit history. No blanket runtime DELETE. Maintenance permissions require a separate design.
- Design an append-only audit event record before shared access. This is a release gate, not one of the nine initial tables.
13. Candidate indexes
Primary and unique constraints provide their own indexes. Review overlapping indexes against queries before migrations.
- user_identities(user_id)
- organization_memberships(user_id, status)
- organization_memberships(organization_id, status)
- workspace_memberships(organization_id, organization_membership_id, status)
- workspace_memberships(organization_id, workspace_id)
- pipelines(organization_id, workspace_id, is_active)
- producer_credentials(organization_id, workspace_id, status)
- producer_credential_scopes(organization_id, workspace_id, pipeline_id)
14. Verification gates
- Identical workspace/pipeline external identifiers in different tenants are accepted.
- Duplicate membership and duplicate scoped identifiers are rejected.
- Mismatched organization/workspace links and credential scope links fail.
- Human identity matching uses verified issuer/subject; ordinary members cannot read sibling workspaces.
- Admin cannot grant owner privileges; last active owner cannot be removed under concurrency.
- Missing, expired, revoked or out-of-scope credentials deny access; no secret leakage.
- Suspended users/organizations and revoked memberships deny access.
- Missing tenant context denies scoped reads/writes; real PostgreSQL tests cover commit, rollback, errors and connection reuse.
- Identity resolution, worker scheduling and maintenance privileges are separately tested.
- Alembic applies reviewed migrations to an isolated database; permissions and rollback/recovery behavior are verified.
- No public/shared deployment before these and operational security/recovery gates pass.
15. Deferred domain entities and outstanding decisions
Pipeline runs, run attempts, producer sources, observations, configuration versions, check results, findings, incidents, incident links/history, work items and audit events are designed incrementally in upcoming phases. Minimum audit, retention, abuse limits and recovery must precede shared deployment. Billing and rich onboarding can wait.

Still to approve: OIDC provider and token-validation configuration, credential verifier scheme, narrow pre-context identity/credential lookup, concurrency rules for revocation/owner continuity, RLS policies, scheduling privileges, retention and role/grant migrations. Do not invent production settings merely to finish the design.
16. References
- PostgreSQL constraints
- PostgreSQL row security
- PostgreSQL SET
- OpenID Connect Core
- SQLAlchemy
- Alembic
17. Phase 02.11 reconciliation
Historical Phase 02.11 checkpoint: both development and isolated test `app` schemas contained the nine migrated records plus Alembic version state. Its statement that authorization was missing predates the owner-approved workspace action policy and assessment-only service. Production authorization integration, RLS, the approved workspace runtime SELECT scope and actual grant application remain incomplete or separately gated. See [proposed SaaS ADR](adr/0008-organization-saas-model.md), [development status](development-status.md) and [security findings](security-model.md). Earlier local management-token plans need a reviewed bootstrap mapping; v0.7 must not defer security gates for shared access. Source identity/deduplication namespace, inactive-pipeline handling of accepted work, sensitive-table grants and audit design remain unresolved. The reference names above are a reading list, not reviewed citations or integration evidence; consult exact-version official sources during implementation review.

## Workspace authorization runtime SELECT scope

**Owner-approved design, 2026-12-30; not applied.** The approved runtime evidence
and response projections require these exact column SELECT sets on the three
workspace-related tables:

| Table | Approved columns | Purpose |
|---|---|---|
| `workspaces` | `id`, `organization_id`, `is_active`, `name`, `slug`, `description` | Bind selected workspace to trusted organization, check activity, return approved detail projection. |
| `workspace_memberships` | `organization_id`, `workspace_id`, `organization_membership_id`, `role`, `status` | Bind active Viewer/Operator grant to exact active organization membership and workspace. `id` is not needed. |
| `pipelines` | `id`, `organization_id`, `workspace_id`, `is_active`, `external_id`, `name`, `slug`, `pipeline_type`, `description` | Bind active pipeline to exact organization/workspace and return approved list/detail fields. |

The previously recorded Phase 03.04 test-runtime baseline is exactly:

| Table | Existing recorded SELECT columns |
|---|---|
| `users` | `id`, `status` |
| `user_identities` | `user_id`, `issuer`, `subject` |
| `organizations` | `id`, `status` |
| `organization_memberships` | `id`, `organization_id`, `user_id`, `role`, `status` |
| `organization_provisioning_requests` | `creator_user_id`, `request_key`, `name`, `slug`, `organization_id` |

That is 17 columns in historical isolated-test evidence, not a fresh database
observation. The approved three-table delta above adds 20 named columns to that
recorded design; do not infer the effective live ACL from this documentation.
The same historical test record reports 14 column-level INSERT privileges, zero
column-level UPDATE privileges, and no table-level SELECT/INSERT/UPDATE on domain
tables. Current development-database privileges remain unverified.

This is a narrow column-level SELECT design. It does not approve table-level
SELECT, PUBLIC access, grant option, or new INSERT/UPDATE/DELETE/TRUNCATE/
REFERENCES/TRIGGER/MAINTAIN privileges. The historical 17-column SELECT set for
identity, account, organization, membership, and provisioning receipt remains a
separate recorded Phase 03.04 test-database fact; it is not a fresh observation
of current development privileges. The approved three-table delta is not applied
to any database. Execution requires separate exact-target authorization and a
fresh isolated-target safety preflight. Never use migrator or owner access as a
runtime fallback. The complete policy and projections are in the [security
model](security-model.md#owner-approved-workspace-action-policy--2026-12-30).

## Phase 02 implementation clarifications

There are **nine** initial tables (sections 2-10); the earlier reconciliation's ten-table count was incorrect. The owner explicitly authorized these nine. Alembic adds its separate `app.alembic_version` bookkeeping table. The initial revision is frozen, dependency-ordered and applied, not dynamic `create_all` at startup.

Slugs use lowercase alphanumeric segments separated by single hyphens. CHECK constraints reject blank required names/identifiers, invalid status/role/type/permission values, empty verifier bytes, non-positive verifier versions and invalid expiry/revocation combinations. Optional contact fields remain nullable and do not grant identity or membership. UUID/time defaults are server-side. SQLAlchemy updates emit `updated_at=now()`; raw SQL writers must explicitly maintain it. PostgreSQL transaction timestamps need not increase within one transaction.

Relationships are read-only ORM navigation (`viewonly=True`), avoiding overlapping composite-key write paths and ORM cascades. Owning services set FK fields explicitly. Ownership immutability, last-owner continuity and action permissions require Phase 03 service/transaction rules; row constraints alone do not enforce them. A bearer verifier and local fake-provider tests were added in Phase 03.02; they do not authenticate producer credentials or prove tenant isolation. Verifier columns are deferred with raise-on-access; this reduces accidental ORM reads but is not encryption or a security boundary against privileged SQL. All candidate indexes are initially represented; overlapping index cost remains subject to measured workload review. Runtime table grants remain separately gated.


## Verified Phase 02 checkpoint

Both `pipesentinel` and `pipesentinel_test` have nine domain tables, 74 columns, nine domain PKs, 13 unique constraints, 10 FKs (six composite), 22 CHECK constraints and eight non-unique indexes. There are 31 indexes including PK/unique and Alembic version indexes. Actual metadata, CHECK definitions, FK tuples/actions, owners and permissions were inspected; 26 PostgreSQL cases and the full 109-test suite passed without skips. Both revision rows are `0001_foundation`; domain rows are empty after tests. Only isolated empty tables underwent roundtrip; development was upgraded non-destructively. No runtime/PUBLIC access to domain/version tables is granted. Old development future-table defaults remain gated for scoped remediation. Earlier notes about blocked authentication or unapplied schema are historical and superseded by this checkpoint.

Canonical migration configuration is `PIPESENTINEL_MIGRATION_DATABASE_URL`; the old bare name is a compatibility alias. A stale alias—not a demonstrated CMD/sandbox issue—caused earlier failed checks. Alembic now sets search_path at connection startup for consistent schema reflection. These infrastructure changes do not enforce the role/action matrix or last-owner continuity.
