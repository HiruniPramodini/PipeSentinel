# ADR 0008: Organization-based SaaS ownership and authorization

**Accepted clarification, 2026-12-28:** approved [P1–P8](../phase03-04-authorization-matrix.md) supersede broad non-owner management wording: only owners manage administrator roles/current administrator targets. Administrators manage eligible ordinary targets only. All owner mutations remain deferred. Last-owner continuity is a future writer requirement, not an implemented assessment concurrency invariant. See [verified implementation](../phase03-04-implementation-review.md); assessment-only implementation is formally owner accepted on 2026-12-28; later implementation remains gated.

**2026-12-27 scoped checkpoint:** the owner accepted [03.03 internal provisioning and isolated verification](../phase03-03-acceptance-review.md), including preserved-volume recovery from 55432 to 15432, 78 PostgreSQL and 353 full-suite passes with zero skips. The accepted requirement for explicit workspace grants applies to every human. Broader authorization/RLS/production gates below remain; lifecycle adapters/linking/status work retain their explicit deferrals.

Status: **Accepted architecture direction; implementation is partial.** Phase 02's nine-table organization/shared-schema persistence foundation is implemented and locally verified. Phase 03.01 direction and Phase 03.02 bearer-token verification are owner accepted. The verifier does not explicitly validate access-token type; deployment/proxy log redaction is unverified. No OIDC provider is deployed. Organization action assessment and trusted membership/target resolution are implemented and scoped owner accepted in Phase 03.04; workspace authorization, machine authentication, tenant transaction context, RLS and security auditing remain unimplemented. Phase 02 verification: 109 tests passed, including 26 PostgreSQL cases; zero failures/skips; one existing Starlette/HTTPX deprecation warning. The Phase 03.02 full suite passed 140 tests including the 26 PostgreSQL cases; the development database was not targeted by that run.

## Context and concept

A tenant is a customer organization. Workspaces group operational resources within that organization, while global human identities may join several organizations. Ownership answers whose data this is; permissions answer which actor may perform an action. Treating workspace IDs or email matches as authorization would conflate those questions.

## Accepted architecture direction

Use one PostgreSQL database and shared `app` schema. `organization_id` is the canonical tenant ID on tenant-owned records. Workspaces belong to exactly one organization; no v0.1 transfer. Scoped unique constraints and composite references prevent mismatched organization/workspace/pipeline links. Global user and issuer/subject identity records are explicitly classified.

Use organization memberships owner/admin/member and explicit workspace operator/viewer grants for pipeline and incident data access, including owners and administrators. Organization management powers remain action-specific; granting oneself workspace access is restricted and audited. Only owners manage owners. Preserve at least one active owner under concurrent membership and user changes. Follow the [database action matrix](../database-design.md), section 12.

Prefer Keycloak for local OIDC evaluation, while keeping application integration provider-independent. Prefer Authorization Code with PKCE and a backend-for-frontend session for later browser integration. These preferences do not authorize provider infrastructure or implementation. Prefer PyJWT with `cryptography`, subject to dependency resolution and smoke checks under the repository policy.

Producer credentials are separate machine principals for one organization/workspace with explicit pipeline `observations:write` scopes. Human management permission does not grant ingestion. Validate all applicable statuses, expiry, revocation and resource scope. High-entropy secrets with a versioned HMAC verifier and separately stored pepper are the accepted design direction; exact encoding, key management and privileged verification path remain implementation gates.

Resolve trusted context from verified identity/key, authorize action/resource, and carry it through services, persistence, jobs and evidence. Use transaction-local RLS read/write policies with restricted runtime roles, application workspace checks and pool-reuse tests. Keep human and machine principals separate. Machine credentials use high-entropy secrets and a reviewed versioned HMAC verifier with a separately stored pepper. Narrow global lookup, bootstrap, worker discovery and maintenance paths must not expose unrestricted evidence. Audit sensitive changes before shared access. No blanket runtime DELETE or new broad sensitive-table grants are implied.

## Industry use, alternatives and tradeoffs

Shared-schema tenancy is a common SaaS pattern: it reduces provisioning and migration overhead and fits one small release unit. It requires disciplined filtering, constraints, permissions and negative tests; noisy neighbors, privileged-role bypass and pooled context leakage remain risks. Workspace grants support teams without provisioning a database for each group.

Alternatives are separate schemas or databases per tenant, which add provisioning, migration and connection-management work while improving operational separation. A single local workspace simplifies initial use but cannot validate SaaS isolation. Revisit separation when measured workload or customer security requirements justify it.

## Approval and verification gates

Implementation gates remain: identity/session/CSRF/logout; bootstrap and verified identity linking; account, membership and revocation semantics; concurrency-safe owner continuity; exact role/action rules; accepted-work behavior after producer revocation; RLS coverage and bypass prevention; narrow lookup/worker/maintenance privileges; effective grants/defaults; audit access, retention and recovery. Then require real PostgreSQL missing/stale-context tests; role/action, sibling-workspace and cross-organization denial; credential expiry/revocation; concurrency; commit/rollback/errors and pool reuse. Development's existing future-table default grants remain gated and unchanged. No shared/public deployment before these and operational gates pass; v0.7 is a workflow milestone, not a security exemption.
