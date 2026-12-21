# ADR 0007: Establish tenant-aware ownership from the foundation

Status: Accepted 2026-12-09 for data and service architecture. Authentication mechanisms, RLS implementation, role matrix and shared-deployment readiness remain unverified proposals.

## Context and concept

A tenant is an organization's ownership/isolation boundary. Adding it after records, jobs and artifacts proliferate risks insecure queries and expensive migrations. Initial operation has one workspace, but the final product includes organizations, teams and potential hosted SaaS.

## Decision and operation

Use explicit non-null tenant ownership, scoped identities/uniqueness, cross-tenant-safe references and mandatory authenticated context in services, persistence, jobs and evidence reads. Classify platform-global records explicitly. Derive context from verified credentials, not arbitrary caller fields. A bootstrap workspace is not an authorization bypass.

Earlier v0.1 local management authentication is an unresolved bootstrap proposal, not implemented behavior. [ADR 0008](0008-organization-saas-model.md) proposes organization ownership, workspace grants and scoped producer credentials. v0.7 covers richer identity/organization workflows; foundational authorization and shared-deployment gates cannot wait for that milestone. PostgreSQL RLS is a proposed defense-in-depth mechanism requiring implementation review/tests, not a completed guarantee. No public/shared deployment before applicable security gates pass. See [security model](../security-model.md).

## Industry use, alternatives and fit

Shared-schema ownership reduces provisioning overhead while demanding rigorous authorization. Separate schemas/databases can improve separation/customization but complicate provisioning and upgrades. Tenant IDs without enforcement are unsafe. A shared database with explicit ownership fits a small monolith and leaves options open without promising rewrite-free evolution.

Benefits are consistent identities, enforceable relationships and early negative tests. Limits include noisy-neighbor risk, scope omissions, privileged roles and context leakage through pools/jobs/artifacts. Tenant awareness is not certification.

## Verification and revisit

Owner-led tests deny cross-tenant reads/writes/links and missing context, including exports, reports and AI retrieval. Before sharing, test roles, revocation, pooled contexts and any RLS policies. Revisit database-per-tenant when customer requirements, workloads or compliance needs justify its operational cost.
