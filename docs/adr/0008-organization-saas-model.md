# ADR 0008: Proposed organization-based SaaS ownership and authorization

Status: **Proposed**, 2026-12-21, Phase 02.11. Owner approval pending. Refines the accepted tenant-aware direction in [ADR 0007](0007-tenant-aware-architecture.md); does not supersede the accepted monorepo, modular-monolith, batch-first or synchronous-access decisions. No tenant isolation is implemented.

## Context and concept

A tenant is a customer organization. Workspaces group operational resources within that organization, while global human identities may join several organizations. Ownership answers whose data this is; permissions answer which actor may perform an action. Treating workspace IDs or email matches as authorization would conflate those questions.

## Proposed decision

Use one PostgreSQL database and shared `app` schema. `organization_id` is the canonical tenant ID on tenant-owned records. Workspaces belong to exactly one organization; no v0.1 transfer. Scoped unique constraints and composite references prevent mismatched organization/workspace/pipeline links. Global user and issuer/subject identity records are explicitly classified.

Use organization memberships owner/admin/member and explicit workspace operator/viewer grants for ordinary members. Owners/admins have organization-wide access under lifecycle/action rules; only owners manage owners. Preserve at least one active owner under concurrent membership and user changes. Follow the [database action matrix](../database-design.md), section 12.

Producer credentials are separate machine principals for one organization/workspace with explicit pipeline `observations:write` scopes. Human management permission does not grant ingestion. Validate all applicable statuses, expiry, revocation and resource scope. Credential-verifier mechanism and privileged verification path remain undecided.

Resolve trusted context from verified identity/key, authorize action/resource, and carry it through services, persistence, jobs and evidence. Plan transaction-local RLS read/write policies with restricted runtime roles, application workspace checks and pool-reuse tests. Narrow global lookup, bootstrap, worker discovery and maintenance paths must not expose unrestricted evidence. Audit sensitive changes before shared access. No blanket runtime DELETE or new broad sensitive-table grants are implied.

## Industry use, alternatives and tradeoffs

Shared-schema tenancy is a common SaaS pattern: it reduces provisioning and migration overhead and fits one small release unit. It requires disciplined filtering, constraints, permissions and negative tests; noisy neighbors, privileged-role bypass and pooled context leakage remain risks. Workspace grants support teams without provisioning a database for each group.

Alternatives are separate schemas or databases per tenant, which add provisioning, migration and connection-management work while improving operational separation. A single local workspace simplifies initial use but cannot validate SaaS isolation. Revisit separation when measured workload or customer security requirements justify it.

## Approval and verification gates

Resolve identity/session/bootstrap, owner concurrency, revocation/accepted-work semantics, RLS/workspace policy boundaries, lookup/discovery privileges and per-table grants. Design audit, retention, quotas and recovery. Then require real PostgreSQL constraint and missing/stale-context tests; role/action, sibling-workspace and cross-organization denial; credential expiry/revocation; concurrency; commit/rollback/errors and pool reuse. [Security model](../security-model.md) records contradictions. No shared/public deployment before these and operational gates pass; v0.7 is a workflow milestone, not a security exemption.
