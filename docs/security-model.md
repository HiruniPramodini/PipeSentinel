# Security model

Status: accepted tenant-aware architectural direction; controls and exact mechanisms below are proposed and unimplemented. Reviewed 2026-12-09. This is not a security certification. Phase 01B.1 changes documentation only.

## Purpose, threats and trust boundaries

Authentication proves which identity or integration is calling; authorization determines what that caller may do. Tenant isolation prevents one organization's data or actions affecting another. Both are necessary for organizational software. A tenant ID in a URL is a selector, not proof of permission.

Protect producer credentials, organization metadata, pipeline evidence, model metrics, incident reports and audit records. Relevant threats include stolen keys, cross-tenant object access, malicious telemetry/log strings, oversized payloads, retry floods, unsafe webhook URLs, excessive AI tool access and accidental administrator exposure. Local loopback reduces exposure but does not make untrusted local requests safe.

Boundaries: external producer to ingestion; operator browser to API; API to database; worker to tenant evidence; optional AI provider outside the deployment; future connector/webhook destination; backup storage outside the live database. Every crossing needs explicit identity, validation, scope and data handling.

## Incremental identity and authorization

v0.1 uses one bootstrap workspace, a distinct local management credential and scoped producer credentials. Fail closed without valid context. Store producer keys as non-recoverable verifiers using a reviewed high-entropy token design, with public key identifier, tenant/source scope, status and timestamps. Show the secret only at creation; never persist it in plaintext or logs. Define rotation overlap, expiry and revocation tests before implementation. The operator secret is configured outside Git and must not grant producer keys administrative access.

v0.7 adds OIDC identity mapping, organization memberships and role-based access. Initial role candidates are administrator, operator and viewer; producer credentials form a separate integration principal. Build an explicit action matrix before implementation, including credential creation/revocation, asset changes, evidence reads, incident transitions, exports and approval actions. Never infer permission from a valid token alone. Membership and key revocation need a documented propagation bound and tests; the exact bound remains open.

Use an established suitable identity provider instead of creating password storage. Alternatives include a self-hosted provider or managed OIDC service, trading operational work against cost/control. Provider selection, session versus bearer-token design, CSRF controls, cookie policy, callback validation and logout semantics require a separate decision. OAuth access authorization and OIDC user identity are related but not interchangeable concepts.

## Tenant-aware foundation

Resolve tenant context from verified identity/key membership and pass it explicitly to application services and worker jobs. Missing context is an error, never an instruction to query all tenants. Use non-null tenant ownership on tenant records and scoped unique/composite foreign-key constraints. Classify platform-global records explicitly. Never accept an arbitrary header/body tenant as authorization.

Tenant scope applies to queries, writes, queue claims/effects, artifact paths, exports, caches, reports, lineage edges, AI retrieval and notification destinations. UUIDs make identifiers less predictable but do not enforce authorization. Prefer consistent not-found/denied responses that avoid disclosing another tenant's object existence.

Application enforcement is required from v0.1. PostgreSQL row-level security is a proposed defense-in-depth control before shared deployment: review owner/privileged-role bypass, use a non-owner runtime role, and set transaction-local context safely with connection pooling. It is not implemented or accepted as a completed isolation mechanism. Test missing/stale context and reused connections. Separate tenant databases are an alternative with stronger operational separation and greater provisioning/migration overhead.

## Secure defaults and privacy

- Publish development services only on loopback. Container-internal binding is distinct from host publication. No public unauthenticated development service.
- Separate migration/runtime database roles. Use parameterized SQL, bounded statement/connection timeouts and least privilege.
- Bound body size, timestamps, field lengths, cardinality, request rate and queued work. In-process limits are not global across replicas; choose shared enforcement before scaled deployment.
- Use explicit browser origins; do not combine wildcard origins with credentialed access. Choose CSRF/session controls with the authentication mechanism.
- Keep secrets outside Git and API responses. Redact headers, connection URLs, telemetry and exception details. Do not dump process configuration for diagnostics.
- Use TLS for remote traffic and verify peer certificates. Secret managers and deployment-specific injection are future choices, not v0.1 dependencies.
- Avoid raw datasets by default. Minimize evidence sent to Gemini or any provider; redact, enforce tenant scope and require explicit configuration. Treat all logs/evidence as untrusted content, never tool instructions.
- Future webhook/connector destinations need SSRF defenses: approved schemes/hosts, redirect and DNS/IP validation, blocked private/metadata targets where inappropriate, bounded response/time budgets and controlled egress. Outbound delivery is not enabled now.

## Approval, audit and retention

Through v1.0, remediation is proposed and reviewed, not autonomously executed. Approval records should bind actor, tenant, evidence snapshot, proposed action and parameters, scope, expiry and outcome; generic incident acknowledgment is not remediation approval. Changed evidence/action scope requires renewed review. Proposed v2.0 automation needs a separate revocable policy, executor permissions, rollback and safety evaluation.

Audit authentication/authorization-sensitive changes, key lifecycle, membership/role changes, configuration, incident transitions, approvals, exports and deletion. Do not include key values or raw sensitive evidence. Access to audit records is itself authorized. An append-only application interface is not tamper-proof storage; stronger retention/integrity guarantees require a concrete design.

Propose 30-day ordinary metadata retention, with investigation holds and separate audit/backup periods still unresolved. Define authorized deletion and restoration behavior in [operations](operations.md). No regulatory compliance claim is made.

## Verification and learning

Require negative tests for each action/role, cross-tenant read/write/link, revoked key, absent context, worker context, artifact/export and AI evidence access. Include resource-abuse and untrusted-evidence tests. Shared deployment is gated on A20 and relevant operational/security checks, not merely the v0.7 label. See [testing strategy](testing-strategy.md).

**LEARN FIRST:** distinguish identity, permission, tenant ownership and database privilege. **DO IT YOURSELF:** when security implementation is authorized, write the action matrix and negative test cases before implementing credentials. Wait for review before proceeding. **INTERVIEW READY:** explain why UUIDs, CORS and a valid JWT each fail to provide complete authorization.

References retained from the 2026-12-09 assessment, not integration verification: [OWASP multi-tenant guidance](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html), [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [Docker daemon access](https://docs.docker.com/engine/security/protect-access/). Recheck exact-version documentation when implementing.
