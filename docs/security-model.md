# Security model

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.

**Owner-approved 03.04 design, 2026-12-28:** [P1–P8](phase03-04-authorization-matrix.md) are accepted. Earlier owner/admin “manage non-owner members” wording is superseded: only owners may assign/remove administrator roles or mutate an existing administrator membership; admins manage current ordinary members only. Implementation is authorized for assessment and trusted resolution only, without new writers, directory output, routes, migrations or grants. Phase 03.04.1–03.04.7 are formally owner accepted within the assessment-only scope on 2026-12-28.

**Formal scoped acceptance, 2026-12-27:** the owner accepted [Phase 03.03](phase03-03-acceptance-review.md) based on preserved-cluster/volume recovery from 55432 to 15432, the reviewed test-only receipt/function migration and grants, 78 PostgreSQL passes and 353 full-suite passes with zero skips and passing static checks. This did not accept all Phase 03, production authentication/authorization or tenant isolation. At that checkpoint, the 03.04 matrix was still pending; it was later approved and scoped accepted on 2026-12-28 as recorded above. Historical evidence below retains its original scope/counts.

Status: Phase 02 is accepted within its local scope; Phase 03.01 architecture, Phase 03.03 internal provisioning and Phase 03.04 assessment work retain their recorded scoped acceptance. Phase 03.02 now requires RFC 9068 access-token typing and claims, bounded JWKS bytes/keys, and a shared per-process refresh gate. Provider-specific human-grant validation, cross-process refresh coordination and deployment/proxy log-redaction evidence remain open. Phase 03.05 workspace assessments are implemented and locally tested; PostgreSQL integration remains pending because its separately gated runtime SELECT scope is unapplied. Provider deployment, browser session/callback flow, identity linking/status management, writers, RLS and tenant isolation remain future or unverified work. No production readiness is established. See [development status](development-status.md).

## Purpose, threats and trust boundaries

Authentication proves which identity or integration is calling; authorization determines what that caller may do. Tenant isolation prevents one organization's data or actions affecting another. Both are necessary for organizational software. A tenant ID in a URL is a selector, not proof of permission.

Protect producer credentials, organization metadata, pipeline evidence, model metrics, incident reports and audit records. Relevant threats include stolen keys, cross-tenant object access, malicious telemetry/log strings, oversized payloads, retry floods, unsafe webhook URLs, excessive AI tool access and accidental administrator exposure. Local loopback reduces exposure but does not make untrusted local requests safe.

Boundaries: external producer to ingestion; operator browser to API; API to database; worker to tenant evidence; optional AI provider outside the deployment; future connector/webhook destination; backup storage outside the live database. Every crossing needs explicit identity, validation, scope and data handling.

## Incremental identity and authorization

**Approved policy; organization and workspace assessment services implemented, routes and mutation enforcement deferred:** follow the [workspace action policy](#owner-approved-workspace-action-policy--2026-12-30). Organization roles are owner/admin/member; all humans, including owners/admins, need explicit workspace operator/viewer grants for supported pipeline reads. Organization management permissions are action-specific; workspace-grant administration and self-grant remain deferred. Admins cannot manage owners. Active user, organization, membership, workspace and applicable grant status are required. Revocation overrides grants. Last-active-owner continuity needs a concurrency-safe protocol.

Global users map from verified OIDC issuer/subject identities, not email matching. Producer credentials are separate machine principals owned by one organization/workspace, with explicit pipeline `observations:write` grants. Missing, expired, revoked or out-of-scope credentials deny ingestion. Human management roles do not grant observation submission. Disclose secrets once and store only a separately reviewed non-recoverable verifier.

**Unresolved:** the earlier local management-token proposal lacks a defined mapping into this identity/membership model. Any bootstrap workflow must be explicit, local-only, auditable and unable to bypass authorization. v0.7 remains the richer organization-management milestone, not permission to defer foundational authorization. Rotation overlap, revocation concurrency/propagation and worker authorization for previously accepted work need decisions and tests.

Use an established suitable identity provider instead of creating password storage. Keycloak is preferred for local evaluation, while the application remains provider-independent. Authorization Code with PKCE and a backend-for-frontend session are preferred browser candidates. Alternatives include managed providers, trading operational work against cost/control. Provider version, callback validation, cookie/CSRF details and logout semantics remain implementation gates. No provider is deployed. OAuth access authorization and OIDC user identity are related but not interchangeable concepts.

**Implemented Phase 03.02 slice:** the API accepts bearer tokens only when the signed JWT header has `typ=at+jwt` or `application/at+jwt` (case-insensitive), uses RS256, and has valid configured issuer/audience and `exp`, `iat`, `jti`, `client_id`, and `sub` claims. Subject, client ID and token ID strings are bounded and reject controls/non-ASCII. This access-token profile follows [RFC 9068](https://www.rfc-editor.org/rfc/rfc9068.html) (reviewed 2026-12-30); the profile's explicit type is required to distinguish ID-token-shaped JWTs. OIDC discovery requires an exact issuer match. Discovery and JWKS responses are read with a 1 MB cap; a JWKS set is limited to 100 keys and rejects ambiguous signing `kid` values. Provider instances for the same issuer share one client/cache and a 1–300 second refresh gate per process (default five seconds), including failed JWKS fetches. Provider request timeout defaults to three seconds. Credential failures use sanitized 401 responses; unavailable or malformed provider responses use sanitized 503 responses. Application handlers do not echo or log bearer credentials in the tested error path. OIDC settings are disabled unless issuer and audience are both configured. Local development may use loopback HTTP; other environments require HTTPS.

**Verification and remaining gates:** focused local tests cover the RFC 9068 type/required claims, ID-token-shaped rejection, capped discovery/JWKS parsing, key-count/duplicate-kid rejection, failed-fetch retry cooldown, and eight concurrent unknown-key lookups. These use deterministic keys and a loopback fake issuer, not a live provider. The RFC profile allows access tokens from client-credentials grants and does not define a universal human-versus-client claim. The verifier checks the shape of `sub` but cannot prove it identifies a person. Before human API use, select an issuer and require a trusted issuer-specific claim or grant policy that excludes client credentials. The shared JWKS gate is process-wide only; multiple API processes do not coordinate refreshes. No proxy or production deployment is configured, so reverse-proxy, server access, tracing and deployment log redaction remain unverified. These are release gates, not claims that the security phase is complete.

This slice does not implement Authorization Code exchange, browser cookies/session/CSRF, provider logout, account bootstrap, identity linking, membership checks, RBAC, producer credentials, RLS, or tenant isolation. It establishes an external principal only.

### Owner-approved workspace action policy — 2026-12-30

The owner accepted a 16-action matrix with 3 organization roles (`owner`, `admin`,
`member`) crossed with 3 workspace-grant states (none, `viewer`, `operator`):
**144 combinations**. Outcomes are identical across organization roles for the
same grant. Every human, including organization owners and admins, needs an
explicit active grant. Organization role never supplies workspace access or
elevates a Viewer grant.

`ALLOW` means assessment eligibility in the current assessment only. It does not
create durable authority or authorize a later mutation. Every future writer must
re-resolve trusted evidence and assess the exact action inside its own transaction.
Missing, inactive, revoked, suspended, unknown, ambiguous, inconsistent,
cross-organization or cross-workspace evidence fails closed. Caller-provided IDs
are selectors, not authority. Never use another user's grant or a privileged
database fallback. Unknown actions deny; recognized unsupported actions remain
DEFERRED and non-allowing.

| Action | No grant | Viewer | Operator | Scope |
|---|---|---|---|---|
| `workspace.view_details` | DENY | ALLOW* | ALLOW* | `id`, `name`, `slug`, `description` |
| `workspace.view_configuration` | DENY | DEFERRED | DEFERRED | No separate configuration contract |
| `pipeline.list` | DENY | ALLOW* | ALLOW* | Active pipelines in exact workspace only |
| `pipeline.view_details` | DENY | ALLOW* | ALLOW* | Exact active pipeline in authorized workspace |
| `pipeline.view_configuration` | DENY | DEFERRED | DEFERRED | No configuration model/contract |
| `pipeline.view_metrics` | DENY | DEFERRED | DEFERRED | No metrics model/contract |
| `pipeline.create` | DENY | DENY | ALLOW* | Eligibility only; no writer or INSERT permission |
| `pipeline.update_metadata` | DENY | DEFERRED | DEFERRED | No approved mutable-field/validation contract |
| `pipeline.update_configuration` | DENY | DEFERRED | DEFERRED | No configuration mutation contract |
| `pipeline.pause` | DENY | DEFERRED | DEFERRED | No pause state/lifecycle contract |
| `pipeline.resume` | DENY | DEFERRED | DEFERRED | No resume state/lifecycle contract |
| `pipeline.trigger_execution` | DENY | DEFERRED | DEFERRED | No execution/run contract |
| `pipeline.delete` | DENY | DEFERRED | DEFERRED | No deletion lifecycle contract |
| `incident.view_details` | DENY | DEFERRED | DEFERRED | No incident model |
| `incident.acknowledge` | DENY | DEFERRED | DEFERRED | No incident model/state |
| `incident.resolve` | DENY | DEFERRED | DEFERRED | No incident model/state |

The four ALLOW* outcomes are assessment eligibility only and apply identically
for Owner, Admin, and Member; all 16 no-grant outcomes are DENY. Viewer is
read-only. Operator receives only the action-specific eligibility shown above.
Workspace discovery/listing and workspace-grant creation, role changes,
revocation, reinstatement, self-grant, and grant administration/audit are outside
this matrix and deferred. Unsupported configuration, metrics, lifecycle,
execution, deletion, and incident actions remain deferred.

The trusted evidence chain is verified issuer/subject → exact local identity and
active user → active organization → exact active organization membership → active
workspace in that organization → active grant bound to that membership and
workspace → exact active pipeline in the same organization/workspace for pipeline
read actions. `workspace_memberships` is the sole source of Viewer/Operator role.
Composite foreign keys support structural consistency but do not replace request
authorization. Lists must be constrained to the trusted workspace in the query
before rows are returned.

### Approved read projections

- Workspace details: `id`, `name`, `slug`, `description`.
- Pipeline details: `id`, `external_id`, `name`, `slug`, `pipeline_type`,
  `description`.
- Pipeline list: `id`, `external_id`, `name`, `slug`, `pipeline_type`; default
  page size 50, maximum 100; no `description`.

The owner approved these projections and the assessment-only backend
implementation/testing scope on 2026-12-30. Resolver-backed service assessments
now return these projections for supported read actions; no HTTP routes or
writers are part of the implementation. Actual PostgreSQL privilege changes
remain separately gated. No migrations, production use, or deferred capability
are authorized by that approval. See the exact SELECT scope in the [database
design](database-design.md#workspace-authorization-runtime-select-scope).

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

## Historical Phase 02 findings and current residuals

- **Resolved:** template password is a placeholder; canonical settings/legacy aliases are tested; both configured roles authenticate. The migration blocker was a key discrepancy (`PIPESENTINEL_MIGRATION_DATABASE_URL` versus the old bare alias), not a verified failure of the canonical password. The actual .env was not modified.
- **Historical foundation grants, with accepted test-only additions:** runtime/PUBLIC have no whole-table domain/version privileges. The current isolated test column/function capabilities are documented in the accepted 03.03 evidence; development permissions were not expanded or reverified by that test migration. Runtime has schema USAGE but no CREATE. App/migrator have no memberships or privileged global flags. New test-database defaults are closed; development old future-table SELECT/INSERT/UPDATE defaults remain unchanged and explicitly gated for scoped remediation. No weakening or global role change was used to pass tests.
- **Producer verifier protection:** credential verifier columns are deferred/raise-on-access and runtime cannot read the table. Producer credential issuance/verification and a privileged lookup mechanism are not implemented. The separate Phase 03.02 human bearer-token verifier does not authenticate producers. ORM representation protections alone are not an authorization boundary.
- **Accepted Phase 03.01 direction:** provider-independent OIDC, Keycloak local preference, backend-for-frontend session candidate, explicit workspace grants for all human pipeline/incident reads, separate machine principals, trusted transaction-local context, RLS defense in depth and least-privilege roles. The workspace action matrix is now owner approved and assessment code is implemented. **Unresolved implementation gates:** CSRF/cookie/logout details, bootstrap/identity linking, narrow lookup, last-owner/user-suspension concurrency, revocation/accepted-work semantics, RLS policies and scoped grants. Row constraints do not enforce those policies.
- **Remaining release gates:** audit/retention, quotas, recovery, dependency warning/security assessment and any prior template-secret exposure/rotation review if the value was used. No compliance or production claim.
- **Evidence limits:** Phase 02's 109-test suite, including 26 PostgreSQL cases, passed at its historical checkpoint. Phase 03 now has focused token, identity, organization and workspace policy tests, but the workspace PostgreSQL suite remains approval-gated. RLS is enabled on zero tables. Connectivity/schema correctness, token authentication and relational ownership are not tenant isolation. No shared/public deployment is authorized.
