# Security model

**2026-12-27 current verification:** [Phase 03.03 evidence](phase03-03-acceptance-review.md) records preserved-volume recovery on 15432, the test-only receipt/function migration and exact grants, 78 PostgreSQL passes and 353 full-suite passes. Historical smaller-suite/55432 and pending-execution descriptions below remain chronology. General authorization/RLS/shared-deployment gates remain open; the [03.04 plan](phase03-04-organization-action-policy-plan.md) is for owner review only.

Status: Phase 02 locally verified and owner accepted. Phase 03.01 architecture direction and Phase 03.02 bearer-token verification are owner accepted. Explicit access-token type validation, JWKS response-size/global refresh bounds and deployment/proxy log-redaction verification remain gaps. OIDC provider deployment, browser session/callback flow, identity lifecycle and all authorization remain future work. Zero tables have RLS enabled; tenant isolation is not established. Development future-table default grants remain gated and unchanged. See [Phase 02 review](phase02-review.md).

## Purpose, threats and trust boundaries

Authentication proves which identity or integration is calling; authorization determines what that caller may do. Tenant isolation prevents one organization's data or actions affecting another. Both are necessary for organizational software. A tenant ID in a URL is a selector, not proof of permission.

Protect producer credentials, organization metadata, pipeline evidence, model metrics, incident reports and audit records. Relevant threats include stolen keys, cross-tenant object access, malicious telemetry/log strings, oversized payloads, retry floods, unsafe webhook URLs, excessive AI tool access and accidental administrator exposure. Local loopback reduces exposure but does not make untrusted local requests safe.

Boundaries: external producer to ingestion; operator browser to API; API to database; worker to tenant evidence; optional AI provider outside the deployment; future connector/webhook destination; backup storage outside the live database. Every crossing needs explicit identity, validation, scope and data handling.

## Incremental identity and authorization

**Accepted design, not implemented:** follow the [database design](database-design.md) action matrix. Organization roles are owner/admin/member; all humans, including owners/admins, need explicit workspace operator/viewer grants for pipeline and incident data access. Organization management permissions are action-specific; self-granting workspace access is restricted and audited. Admins cannot manage owners. Active user, organization, membership, workspace and applicable grant status are required. Revocation overrides grants. Last-active-owner continuity needs a concurrency-safe protocol.

Global users map from verified OIDC issuer/subject identities, not email matching. Producer credentials are separate machine principals owned by one organization/workspace, with explicit pipeline `observations:write` grants. Missing, expired, revoked or out-of-scope credentials deny ingestion. Human management roles do not grant observation submission. Disclose secrets once and store only a separately reviewed non-recoverable verifier.

**Unresolved:** the earlier local management-token proposal lacks a defined mapping into this identity/membership model. Any bootstrap workflow must be explicit, local-only, auditable and unable to bypass authorization. v0.7 remains the richer organization-management milestone, not permission to defer foundational authorization. Rotation overlap, revocation concurrency/propagation and worker authorization for previously accepted work need decisions and tests.

Use an established suitable identity provider instead of creating password storage. Keycloak is preferred for local evaluation, while the application remains provider-independent. Authorization Code with PKCE and a backend-for-frontend session are preferred browser candidates. Alternatives include managed providers, trading operational work against cost/control. Provider version, callback validation, cookie/CSRF details and logout semantics remain implementation gates. No provider is deployed. OAuth access authorization and OIDC user identity are related but not interchangeable concepts.

**Implemented Phase 03.02 slice:** the API accepts bearer access tokens and verifies RS256 signature, configured issuer and audience, required `exp`/`iss`/`aud`/`sub` claims, and token time validity. OIDC discovery requires an exact issuer match. JWKS uses PyJWT's key-set cache (300-second default) and unknown-`kid` refresh with a bounded five-second default cooldown. Provider request timeout defaults to three seconds. Key material is never logged; credential failures use sanitized 401 responses, while unavailable discovery/JWKS returns sanitized 503. `/api/v1/auth/me` returns only verified issuer and subject. OIDC settings are disabled unless issuer and audience are both configured. Local development may use loopback HTTP; other environments require HTTPS.

**Owner acceptance and residual security gates:** 140 tests pass, including focused concurrent refresh coverage. PyJWT's signing-key lookup lock serializes refresh/lookups per client, and the test confirms eight concurrent unknown-key lookups produced one JWKS refresh. Cache TTL (300 seconds), unknown-key cooldown (five seconds) and network timeout (three seconds) bound JWKS requests per process. JWKS response bytes are not capped by the adapter, and multi-process refresh rate has not been measured or globally coordinated. The verifier does not inspect a standardized `typ=at+jwt` header or provider-specific access-token marker; a correctly signed/audience-matching non-access JWT is not explicitly distinguished. Decide a provider-compatible access-token type policy and test ID-token rejection before shared exposure. Application auth responses do not echo token values and this code emits no token logs, but reverse-proxy, server access, tracing and deployment log redaction were not verified.

This slice does not implement Authorization Code exchange, browser cookies/session/CSRF, provider logout, account bootstrap, identity linking, membership checks, RBAC, producer credentials, RLS, or tenant isolation. It establishes an external principal only.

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

## Current findings after Phase 02 verification

- **Resolved:** template password is a placeholder; canonical settings/legacy aliases are tested; both configured roles authenticate. The migration blocker was a key discrepancy (`PIPESENTINEL_MIGRATION_DATABASE_URL` versus the old bare alias), not a verified failure of the canonical password. The actual .env was not modified.
- **Verified current grants:** runtime and PUBLIC have no domain/version table privileges in either database. Runtime has schema USAGE but no CREATE. App/migrator have no memberships or privileged global flags. New test-database defaults are closed; development old future-table SELECT/INSERT/UPDATE defaults remain unchanged and explicitly gated for scoped remediation. No weakening or global role change was used to pass tests.
- **Producer verifier protection:** credential verifier columns are deferred/raise-on-access and runtime cannot read the table. Producer credential issuance/verification and a privileged lookup mechanism are not implemented. The separate Phase 03.02 human bearer-token verifier does not authenticate producers. ORM representation protections alone are not an authorization boundary.
- **Accepted Phase 03.01 direction:** provider-independent OIDC, Keycloak local preference, backend-for-frontend session candidate, explicit workspace grants for all human pipeline/incident reads, separate machine principals, trusted transaction-local context, RLS defense in depth and least-privilege roles. **Unresolved implementation gates:** CSRF/cookie/logout details, bootstrap/identity linking, narrow lookup, last-owner/user-suspension concurrency, revocation/accepted-work semantics, precise workspace actions, RLS policies and scoped grants. Row constraints do not enforce those policies.
- **Remaining release gates:** audit/retention, quotas, recovery, dependency warning/security assessment and any prior template-secret exposure/rotation review if the value was used. No compliance or production claim.
- **Evidence limits:** Phase 02's 109-test suite, including 26 PostgreSQL cases, passed; Phase 03.02 adds focused human-token tests. Phase 03 role/action/cross-tenant/RLS tests do not exist. RLS is enabled on zero tables. Connectivity/schema correctness, token authentication and relational ownership are not tenant isolation. No shared/public deployment is authorized.
