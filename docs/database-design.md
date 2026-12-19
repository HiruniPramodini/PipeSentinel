# PipeSentinel Database Design

## 1. Overview

Status: Proposed — pending owner approval and implementation.

PipeSentinel is a production-oriented, multi-tenant B2B SaaS
platform for data and machine learning pipeline reliability
and observability.

The initial database design supports:

- Organization-level tenant ownership
- Human user identities
- Role-based access control
- Workspace-level authorization
- Data and ML pipeline registration
- Scoped machine credentials
- Database relationship integrity
- Future PostgreSQL Row-Level Security

## 2. Database Architecture

| Specification | Decision |
|---|---|
| Database engine | PostgreSQL 18 |
| Database name | pipesentinel |
| Application schema | app |
| Architecture | Shared database, shared schema |
| Tenant boundary | Organization |
| Tenant identifier | organization_id |
| Primary identifiers | UUID |
| ORM | SQLAlchemy |
| Migration management | Alembic |
| Database driver | Psycopg |
| Database access | Synchronous |
| Timestamp type | TIMESTAMPTZ |
| Initial deletion policy | Restrict hard deletion |

All schema definitions below are proposed.

## 3. Database Conventions

- Use snake_case for table and column names.
- Use plural table names.
- Use id for individual primary keys.
- Use descriptive foreign-key names.
- Generate UUID identifiers by default.
- Use NOT NULL for required fields.
- Store timezone-aware timestamps.
- Standardize application timestamp presentation to UTC.
- Use explicit CHECK constraints for allowed status values.
- Name constraints consistently.
- Use organization_id as the canonical tenant identifier.
- Prevent cross-organization references.
- Do not store plaintext credentials.
- Use Alembic for application schema migrations.
- Make ownership relationships immutable in the first release.

UUID-based identifiers do not replace authorization.

The initial UUID default is gen_random_uuid().

Creation and modification timestamps default to NOW().
The application must explicitly maintain updated_at when
records are modified.

---

## 4. Organizations

Table name: organizations

Purpose:

Represents a customer organization and the primary tenant
ownership boundary of PipeSentinel.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | Organization identifier |
| name | VARCHAR(150) | NOT NULL | Organization name |
| slug | VARCHAR(100) | UNIQUE, NOT NULL | URL-friendly identifier |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'active' | Organization status |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Modification time |

Allowed status values:

- active
- suspended
- archived

Additional constraints:

- CHECK status IN ('active', 'suspended', 'archived')
- UNIQUE (slug)
- Name and slug must not be blank.
- Slug must follow an agreed lowercase URL-safe format.

Relationships:

- One organization has many workspaces.
- One organization has many organization memberships.
- One organization owns many pipelines through workspaces.
- One organization owns many producer credentials.

Design decisions:

- Organizations represent tenants.
- Organization identifiers are immutable.
- Organization suspension must prevent normal tenant access.
- Hard deletion is restricted until a retention and deletion
  workflow is implemented.

---

## 5. Users

Table name: users

Purpose:

Stores global human user accounts independently of
organization membership.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | User identifier |
| email | VARCHAR(254) | NULLABLE | Contact email |
| display_name | VARCHAR(150) | NOT NULL | Display name |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'active' | User status |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Modification time |

Allowed status values:

- active
- suspended
- archived

Additional constraints:

- CHECK status IN ('active', 'suspended', 'archived')
- Display name must not be blank.

Relationships:

- One user has many external identities.
- One user has many organization memberships.

Design decisions:

- Users do not directly contain organization roles.
- A user can belong to multiple organizations.
- Email is not the authoritative authentication identifier.
- Email must not automatically grant organization access.
- Password management is delegated to the selected
  identity provider.

---

## 6. User Identities

Table name: user_identities

Purpose:

Maps an authenticated external identity to an internal user.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | Identity identifier |
| user_id | UUID | FK, NOT NULL | Internal user |
| issuer | TEXT | NOT NULL | Identity provider issuer |
| subject | VARCHAR(255) | NOT NULL | Provider subject identifier |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |

Foreign keys:

- user_id REFERENCES users(id) ON DELETE RESTRICT

Unique constraints:

- UNIQUE (issuer, subject)

Design decisions:

- Use the verified issuer and subject together to identify
  an external identity.
- One internal user may have multiple linked identities.
- Account linking requires an explicit verified workflow.
- Do not store external access tokens or passwords here.

---

## 7. Organization Memberships

Table name: organization_memberships

Purpose:

Connects human users with organizations and defines
organization-level permissions.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | Membership identifier |
| organization_id | UUID | FK, NOT NULL | Organization reference |
| user_id | UUID | FK, NOT NULL | User reference |
| role | VARCHAR(20) | NOT NULL | Organization role |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'active' | Membership status |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Modification time |

Allowed roles:

- owner
- admin
- member

Allowed status values:

- active
- suspended
- revoked

Foreign keys:

- organization_id REFERENCES organizations(id)
  ON DELETE RESTRICT

- user_id REFERENCES users(id)
  ON DELETE RESTRICT

Unique constraints:

- UNIQUE (organization_id, user_id)
- UNIQUE (organization_id, id)

Check constraints:

- CHECK role IN ('owner', 'admin', 'member')
- CHECK status IN ('active', 'suspended', 'revoked')

Design decisions:

- A user may have different roles in different organizations.
- A user must not have duplicate membership in an organization.
- Every active organization must retain at least one active owner.
- Last-owner removal must be prevented through transactional
  application logic with appropriate concurrency control.
- Revoked membership must no longer grant access.
- An owner or admin receives organization-wide access according
  to the approved permission matrix.

---

## 8. Workspaces

Table name: workspaces

Purpose:

Provides organization-owned operational groups for
data and ML pipelines.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | Workspace identifier |
| organization_id | UUID | FK, NOT NULL | Owning organization |
| name | VARCHAR(100) | NOT NULL | Workspace name |
| slug | VARCHAR(100) | NOT NULL | URL-friendly identifier |
| description | TEXT | NULLABLE | Workspace description |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE | Workspace availability |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Modification time |

Foreign keys:

- organization_id REFERENCES organizations(id)
  ON DELETE RESTRICT

Unique constraints:

- UNIQUE (organization_id, slug)
- UNIQUE (organization_id, id)

Additional validation:

- Name and slug must not be blank.
- Slug must follow the agreed URL-safe format.

Relationships:

- One organization has many workspaces.
- One workspace has many pipelines.
- One workspace has many workspace membership records.
- One workspace has many producer credentials.

Design decisions:

- Every workspace belongs to exactly one organization.
- Organizations may reuse workspace names and slugs used by
  other organizations.
- Workspaces cannot be transferred between organizations
  in the initial release.

---

## 9. Workspace Memberships

Table name: workspace_memberships

Purpose:

Defines explicit workspace-level permissions for
organization members.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | Workspace membership ID |
| organization_id | UUID | NOT NULL | Tenant ownership |
| workspace_id | UUID | NOT NULL | Workspace reference |
| organization_membership_id | UUID | NOT NULL | Organization membership |
| role | VARCHAR(20) | NOT NULL | Workspace role |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'active' | Grant status |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Modification time |

Allowed roles:

- operator
- viewer

Allowed status values:

- active
- revoked

Composite foreign keys:

- (organization_id, workspace_id)
  REFERENCES workspaces(organization_id, id)
  ON DELETE RESTRICT

- (organization_id, organization_membership_id)
  REFERENCES organization_memberships(organization_id, id)
  ON DELETE RESTRICT

Unique constraints:

- UNIQUE (workspace_id, organization_membership_id)

Check constraints:

- CHECK role IN ('operator', 'viewer')
- CHECK status IN ('active', 'revoked')

Design decisions:

- A workspace member must belong to the same organization
  as the workspace.
- Active workspace access requires active user, organization,
  organization membership, workspace and workspace grant.
- Ordinary organization members receive explicit workspace grants.
- Organization owners and administrators receive broader access
  according to the organization permission matrix.
- Revoking organization membership overrides workspace grants.

---

## 10. Pipelines

Table name: pipelines

Purpose:

Stores registered external data and machine learning
pipelines monitored by PipeSentinel.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | Pipeline identifier |
| organization_id | UUID | NOT NULL | Tenant ownership |
| workspace_id | UUID | NOT NULL | Owning workspace |
| external_id | VARCHAR(255) | NOT NULL | External pipeline identifier |
| name | VARCHAR(150) | NOT NULL | Pipeline display name |
| slug | VARCHAR(150) | NOT NULL | URL-friendly identifier |
| pipeline_type | VARCHAR(20) | NOT NULL | Pipeline category |
| description | TEXT | NULLABLE | Pipeline description |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE | Pipeline availability |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Modification time |

Allowed pipeline types:

- data
- ml

Composite foreign keys:

- (organization_id, workspace_id)
  REFERENCES workspaces(organization_id, id)
  ON DELETE RESTRICT

Unique constraints:

- UNIQUE (organization_id, workspace_id, external_id)
- UNIQUE (organization_id, workspace_id, slug)
- UNIQUE (organization_id, workspace_id, id)

Check constraints:

- CHECK pipeline_type IN ('data', 'ml')
- Name, slug and external_id must not be blank.

Relationships:

- One workspace has many pipelines.
- One pipeline will have many logical pipeline runs.
- One pipeline may have multiple authorized producer credentials.

Design decisions:

- The internal UUID is distinct from an external pipeline identifier.
- External pipeline identifiers are unique within a workspace.
- Integration-specific namespaces may be introduced when
  multiple external producer systems require them.
- A pipeline cannot belong to another organization's workspace.
- Pipeline execution status is stored separately in future
  pipeline_runs and run_attempts tables.
- Pipeline registration and execution monitoring remain
  distinct responsibilities.

---

## 11. Producer Credentials

Table name: producer_credentials

Purpose:

Represents machine credentials used by external data
and ML pipelines to authenticate with PipeSentinel.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | Credential identifier |
| organization_id | UUID | NOT NULL | Tenant ownership |
| workspace_id | UUID | NOT NULL | Credential workspace |
| name | VARCHAR(100) | NOT NULL | Credential display name |
| public_key_id | VARCHAR(64) | UNIQUE, NOT NULL | Public lookup identifier |
| secret_verifier | BYTEA | NOT NULL | Non-recoverable secret verifier |
| verifier_version | SMALLINT | NOT NULL | Verification scheme version |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'active' | Credential status |
| expires_at | TIMESTAMPTZ | NOT NULL | Credential expiry |
| revoked_at | TIMESTAMPTZ | NULLABLE | Revocation time |
| last_used_at | TIMESTAMPTZ | NULLABLE | Last recorded use |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Modification time |

Allowed status values:

- active
- revoked

Composite foreign keys:

- (organization_id, workspace_id)
  REFERENCES workspaces(organization_id, id)
  ON DELETE RESTRICT

Unique constraints:

- UNIQUE (public_key_id)
- UNIQUE (organization_id, workspace_id, id)

Check constraints:

- CHECK status IN ('active', 'revoked')
- CHECK expires_at > created_at
- CHECK verifier_version > 0
- Revoked credentials must have revoked_at.
- Active credentials must have revoked_at set to NULL.

Design decisions:

- Generate high-entropy machine secrets.
- Display the original secret only when issuing it.
- Never store the plaintext secret.
- Use a reviewed, versioned verification mechanism.
- Do not expose secret verifiers through application APIs.
- Expiration is evaluated during authentication, rather
  than relying on an expired status stored in the table.
- Credentials do not grant human administrative permissions.
- Credentials belong to one organization and one workspace.
- Credential access is explicitly restricted to pipeline scopes.
- Revocation is irreversible; rotation creates a replacement
  credential and retires the previous one.
- Revocation stops new ingestion requests. Processing already
  accepted observations may continue under worker authorization.

The concrete credential format, verifier algorithm, key
management and rotation implementation require a separate
security design review.

---

## 12. Producer Credential Scopes

Table name: producer_credential_scopes

Purpose:

Defines which pipelines a producer credential can access.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK, DEFAULT gen_random_uuid() | Scope identifier |
| organization_id | UUID | NOT NULL | Tenant ownership |
| workspace_id | UUID | NOT NULL | Workspace ownership |
| credential_id | UUID | NOT NULL | Producer credential |
| pipeline_id | UUID | NOT NULL | Authorized pipeline |
| permission | VARCHAR(50) | NOT NULL | Authorized operation |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Creation time |

Initial permission:

- observations:write

Composite foreign keys:

- (organization_id, workspace_id, credential_id)
  REFERENCES producer_credentials(
    organization_id, workspace_id, id
  )
  ON DELETE RESTRICT

- (organization_id, workspace_id, pipeline_id)
  REFERENCES pipelines(
    organization_id, workspace_id, id
  )
  ON DELETE RESTRICT

Unique constraints:

- UNIQUE (credential_id, pipeline_id, permission)

Check constraints:

- CHECK permission IN ('observations:write')

Design decisions:

- One credential may authorize multiple pipelines.
- Credential scope must belong to the same organization
  and workspace as the credential and pipeline.
- A credential without an applicable scope receives no access.
- Credential scopes do not bypass organization suspension,
  credential revocation or expiration.
- Scope removal must occur through an authorized and audited
  management workflow.

---

## 13. Entity Relationships

- Organization 1:N Organization Membership
- User 1:N Organization Membership
- User 1:N User Identity
- Organization 1:N Workspace
- Organization Membership 1:N Workspace Membership
- Workspace 1:N Workspace Membership
- Workspace 1:N Pipeline
- Workspace 1:N Producer Credential
- Producer Credential 1:N Producer Credential Scope
- Pipeline 1:N Producer Credential Scope

Many-to-many relationships:

- Users and organizations through organization_memberships.
- Organization members and workspaces through
  workspace_memberships.
- Producer credentials and pipelines through
  producer_credential_scopes.

---

## 14. Initial Index Strategy

Primary-key and unique-constraint indexes are maintained
by PostgreSQL.

Additional candidate indexes:

- user_identities(user_id)
- organization_memberships(user_id, status)
- organization_memberships(organization_id, status)
- workspace_memberships(
    organization_id, organization_membership_id, status
  )
- workspace_memberships(organization_id, workspace_id)
- pipelines(organization_id, workspace_id, is_active)
- producer_credentials(organization_id, workspace_id, status)
- producer_credential_scopes(
    organization_id, workspace_id, pipeline_id
  )

Review index overlap before implementation.

Foreign-key declarations do not automatically create
indexes on all referencing columns.

Measure query performance before introducing further indexes.

---

## 15. Tenant Isolation Strategy

Use defense in depth:

1. Authenticate the human or machine caller.
2. Resolve verified organization ownership.
3. Check organization and workspace permissions.
4. Establish transaction-local database tenant context.
5. Scope queries to authorized resources.
6. Enforce composite foreign-key relationships.
7. Apply PostgreSQL Row-Level Security policies.
8. Commit or roll back the transaction.
9. Return the database connection safely to the pool.

Every new tenant transaction requires fresh trusted context.

Missing context must fail closed.

Organization-level RLS alone does not implement workspace
authorization.

Do not trust tenant identifiers supplied in request payloads
without verifying caller permissions.

RLS policies must be tested with the restricted runtime role,
including pooled connection reuse.

Global user identity resolution, membership discovery and
credential verification require separately reviewed,
narrowly scoped access paths.

The runtime application role must not own domain tables or
have unrestricted RLS-bypass privileges.

Worker scheduling must be separately designed so that
cross-organization job discovery does not expose unrestricted
tenant evidence.

---

## 16. Initial Permission Matrix

| Action | Owner | Admin | Operator | Viewer | Producer |
|---|---|---|---|---|---|
| Transfer ownership | Yes | No | No | No | No |
| Manage organization members | Yes | Yes | No | No | No |
| Create workspaces | Yes | Yes | No | No | No |
| Manage pipelines | Yes | Yes | Yes | No | No |
| View monitoring results | Yes | Yes | Yes | Yes | No |
| Manage incidents | Yes | Yes | Yes | No | No |
| Manage producer credentials | Yes | Yes | No | No | No |
| Submit producer observations | No | No | No | No | Scoped |

Operators and viewers are limited to their authorized workspaces.

Producer credentials are restricted to explicitly granted
pipelines and operations.

Ordinary members without workspace grants cannot access
workspace resources.

Platform administration is separate from customer roles.

---

## 17. Deletion and Lifecycle Strategy

Use restrictive foreign-key deletion behavior initially.

Prefer explicit suspension, archiving or revocation for
organization, user, membership and credential lifecycle changes.

Hard deletion, retention, backup restoration and privacy
requirements will be implemented through separately reviewed
maintenance workflows.

The application runtime role must not receive blanket DELETE
or unrestricted UPDATE privileges.

Credential verification data and future audit records require
specific privilege policies.

Audit history must not be editable by ordinary application
operations.

---

## 18. Acceptance Criteria

Before shared deployment, verify:

- Organizations have independent ownership boundaries.
- A user can belong to multiple organizations.
- Organization membership cannot be duplicated.
- Different organizations can reuse workspace slugs.
- Cross-organization workspace membership is rejected.
- Cross-organization pipeline ownership is rejected.
- Cross-workspace credential scopes are rejected.
- Credentials cannot access ungranted pipelines.
- Expired credentials cannot authenticate.
- Revoked credentials cannot authenticate.
- Suspended organizations cannot access normal resources.
- Revoked organization membership blocks workspace access.
- Restricted members cannot access sibling workspaces.
- Last-owner removal is prevented under concurrent requests.
- Missing tenant context does not expose tenant records.
- Pooled connections cannot leak previous tenant context.
- Credential secrets do not appear in logs or API responses.
- Migration and runtime roles have appropriate separation.
- All tenant isolation behavior is tested using PostgreSQL.

---

## 19. Future Database Entities

These entities will be designed in later implementation phases:

- producer_sources
- pipeline_runs
- run_attempts
- observations
- monitoring_configurations
- check_results
- findings
- incidents
- incident_findings
- incident_history
- work_items
- audit_events

Later extensions may include:

- datasets
- models
- model_versions
- prediction_metrics
- drift_results
- anomaly_results
- notification_rules
- organization_limits
- organization_invitations

The initial nine-table design does not represent the entire
PipeSentinel product schema.

---

## 20. Implementation Sequence

1. Approve database ownership and authorization decisions.
2. Reconcile architecture documentation and ADRs.
3. Implement SQLAlchemy engine.
4. Implement database session and transaction management.
5. Implement database readiness checks.
6. Implement declarative ORM foundation.
7. Implement organization and identity models.
8. Implement workspace and membership models.
9. Implement pipeline and credential models.
10. Configure Alembic.
11. Generate and review migrations.
12. Apply migrations in an isolated development database.
13. Implement table-specific privileges.
14. Implement authentication, authorization and RLS policies.
15. Implement PostgreSQL integration and isolation tests.
16. Review all evidence before enabling shared access.

No production readiness or tenant isolation is claimed until
the implementation has been verified.

## 21. References

- PostgreSQL Constraints:
  https://www.postgresql.org/docs/18/ddl-constraints.html

- PostgreSQL Row-Level Security:
  https://www.postgresql.org/docs/18/ddl-rowsecurity.html

- OpenID Connect:
  https://openid.net/specs/openid-connect-core-1_0.html

- SQLAlchemy:
  https://docs.sqlalchemy.org/

- Alembic:
  https://alembic.sqlalchemy.org/