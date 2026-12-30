# REST API and telemetry contracts

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.

**Owner-approved 03.04 design, 2026-12-28:** [P1–P8](phase03-04-authorization-matrix.md) are accepted. Earlier owner/admin “manage non-owner members” wording is superseded: only owners may assign/remove administrator roles or mutate an existing administrator membership; admins manage current ordinary members only. Implementation is authorized for assessment and trusted resolution only, without new writers, directory output, routes, migrations or grants. Phase 03.04.1–03.04.7 are formally owner accepted within the assessment-only scope on 2026-12-28.

**Scoped owner acceptance, 2026-12-27:** [03.03 internal services and local database verification](phase03-03-acceptance-review.md) are accepted; no new account/organization HTTP route is mounted. Lifecycle HTTP adapters remain future 03.08 work. Successful linking/global status management remain separately authorized v0.7 work with all security requirements preserved. This is not production API or complete authentication/authorization acceptance.

Status: versioned REST and telemetry contracts are Accepted architectural direction. Domain paths/fields/transitions remain proposed; `/health` and `/ready` are implemented as specified in the Phase 02 section below. Reviewed 2026-12-21.

## Owner-approved workspace read projections

The owner approved these response projections on 2026-12-30. Assessment services
return these fields when the supported read action is eligible. No workspace or
pipeline HTTP routes are implemented or authorized by this approval.

| Action | Projection and bounds |
|---|---|
| `workspace.view_details` | `id`, `name`, `slug`, `description` |
| `pipeline.view_details` | `id`, `external_id`, `name`, `slug`, `pipeline_type`, `description` |
| `pipeline.list` | `id`, `external_id`, `name`, `slug`, `pipeline_type`; default page size 50, maximum 100; omit `description` |

Pipeline list queries must be scoped to one trusted active workspace and return
only active pipelines. Caller-provided IDs select a resource but do not establish
authorization. See the [workspace authorization policy](security-model.md#owner-approved-workspace-action-policy--2026-12-30).
There is no owner-approved workspace-route denial/status contract yet. Future
routes must not disclose whether a foreign or inaccessible resource exists;
mapping DENY and DEFERRED to an external denial response remains a separate API
review. No such routes are currently implemented.

## Why contracts matter

A contract defines the meaning of inputs, outputs and failures across a boundary. It lets an external pipeline integrate without importing backend code. Industry teams use schemas, compatibility policy and contract tests to evolve clients safely. REST/JSON is suitable for the initial batch producer; a message broker or standards adapter is an alternative only when justified.

Propose `/api/v1` for management and ingestion resources, with a separate telemetry envelope `contract_version`. Route version and event-schema version solve different problems. Generate OpenAPI from reviewed models and test that documented behavior matches execution. A Python SDK wraps the public contract; server validation remains authoritative.

Candidate resources: pipelines/assets, runs/attempts, observations/receipts, checks/findings and incidents. Organization, model, lineage, key-management, export and notification resources follow their release gates. Do not create endpoints merely to fill the roadmap.

## Proposed event envelope

| Field | Meaning and validation |
|---|---|
| `contract_version` | Supported envelope version; reject unsupported versions clearly |
| `source_id`, `event_id` | Stable producer identity and retry identity within authenticated tenant scope |
| `asset_id`, `run_id`, `attempt_id` | Registered references and explicit retry attempts; verify tenant/source authorization |
| `event_type` | Typed event such as started, succeeded or failed, with documented payload |
| `occurred_at` | Timezone-aware occurrence time; normalize to UTC and bound unreasonable values |
| `payload` | Event-specific schema with limits; no arbitrary unrestricted object |

Server assigns `received_at`, durable receipt ID, schema/integrity metadata and tenant ownership derived from credentials. If a tenant selector is later accepted, verify membership; never trust it independently. Define canonical validated content for conflict comparison so key order/transport whitespace do not create false conflicts. Preserve original provenance within privacy/retention policy.

## Durable acknowledgment and idempotency

Proposed behavior: validate and authorize, then persist observation and work item in one transaction. Return success only after commit. A new accepted observation can return 202 with a receipt: accepted does not mean checks completed. Same tenant/source/event ID plus equivalent validated content returns the original receipt. Changed content under that identity returns 409. If the response is lost after commit, retrying the same ID recovers the original receipt.

No exactly-once-delivery promise. Processing is at least once with idempotent effects. Every check result references observation, method/configuration version and evidence. Replays using a new method version are new evaluations rather than accidental duplicates. Retention must preserve a deduplication record for the supported retry horizon; propose seven days initially. Reject out-of-horizon automatic replay or use an explicit controlled replay workflow. Final retry horizon and deduplication retention require review together.

Proposed error model: stable machine code, safe message, request ID and optional field errors. Use 401 for invalid/missing credentials, 403 for denied actions, consistent non-disclosing 404 behavior for inaccessible objects, 409 for conflicts, 422 for invalid payloads, 413 for excess size, and 429/503 with retry guidance for limits/unavailability. Do not expose stack traces, SQL, secrets or other tenants' IDs. Final status semantics must be fixed by tests before SDK release.

## Ordering, retries and duration

Store observations immutably within retention policy; reconcile derived run state rather than overwriting evidence. Started, succeeded and failed apply to an attempt. A retry has a new attempt ID. A late start cannot regress a terminal attempt to running. Contradictory terminal events should produce an inspectable conflict, not last-write-wins success. Corrections need an explicit authorized mechanism. A successful retry can change aggregate run outcome without deleting earlier failure evidence.

Missing completion is an overdue/unknown observation relative to schedule and grace, not proof of an execution exception. Version freshness configuration, timezone and lateness handling. Compute duration only from compatible timestamps for the same attempt, flag negative/inconsistent intervals, and distinguish producer duration from receipt latency. Cross-host clock accuracy is a limitation.

SDK retries should preserve event ID, use bounded backoff/jitter and timeouts, and honor retry guidance. Do not blindly retry validation, authorization or conflict errors. Document whether producer failure to report blocks the pipeline; initial recommendation is configurable fail-open reporting with a visible local error, not silently swallowed failures.

## Compatibility and limits

Prefer additive compatible changes, explicit unknown-field policy, cursor pagination with stable ordering, and bounded list/filter operations. Do not remove/rename fields or alter meanings within a promised compatible contract. Publish deprecation windows before external adoption; exact support period is unresolved. Contract versions are not the same as product release tags.

Proposed local body cap: 64 KiB per event; baseline benchmark payload: 1 KiB. Batch ingestion is not required for v0.1; if added, define per-item versus whole-request atomicity explicitly. Profiles summarize datasets rather than uploading entire raw tables. Rate limits must be scoped to tenant/key and overall capacity; numbers remain provisional.

## Verification and owner task

Contract tests cover schemas/OpenAPI, credential scope, all failure responses, identical/conflicting retries, tenant collisions, reordered/late events and retry-attempt transitions. Database integration tests prove atomic enqueue and durable receipt recovery.

**LEARN FIRST:** HTTP success, durable acceptance and completed processing are separate states. **DO IT YOURSELF:** when implementation is authorized, specify a small run-event state table and request/response examples, then implement the first contract tests independently. **INTERVIEW READY:** explain how a producer should retry after a timeout without knowing whether commit occurred.

## Phase 02.11 SaaS contract reconciliation

**Proposal:** `organization_id` is canonical tenant ownership; workspace/resource IDs are selectors checked against verified context. Human OIDC membership/grants and producer authentication are separate flows. Producers receive explicit pipeline `observations:write` scopes within one organization/workspace. Human roles do not implicitly ingest. Missing/inactive grants, expiry, revocation and suspended/inactive resources deny access. See [database design](database-design.md) for the proposed role/action matrix. API routes and payloads remain unimplemented; source identity and deduplication namespaces must be reconciled with the workspace-scoped pipeline external ID before contract freeze.

**Accepted Phase 03.01 direction:** human authentication uses provider-independent OIDC. A verified principal represents the configured issuer and subject; email is not an identity-linking key. Authentication does not itself grant organization or workspace access.

**Implemented Phase 03.02 contract:** `GET /api/v1/auth/me` requires `Authorization: Bearer <token>` and returns `{"issuer":"...","subject":"..."}` after RS256, issuer/audience and RFC 9068 JWT access-token profile verification. The verifier requires `typ=at+jwt` or `application/at+jwt`, plus `exp`, `iss`, `aud`, `sub`, `iat`, `jti`, and `client_id`. Missing/malformed/invalid credentials return a generic 401 with `WWW-Authenticate: Bearer`; provider discovery/key unavailability returns a generic 503. Responses do not include token values or provider error details. The access-token profile and subject shape do not establish that `sub` is a human; a provider-specific human-grant claim is required before human API use. Reverse-proxy, server access and tracing redaction are not verified. No cookie/session or authorization-code callback is implemented. Future protected resource contracts retain 403 for an authenticated but unauthorized action and 404 for inaccessible cross-tenant resources where needed to limit enumeration.

## Implemented Phase 02 process health contracts

`GET /health` returns HTTP 200 with `{"status":"healthy","service":"pipesentinel-backend"}` independently of database reachability. `GET /ready` returns HTTP 200 with `{"status":"ready","service":"pipesentinel-backend"}` after `SELECT 1`, or HTTP 503 with `{"status":"not_ready","service":"pipesentinel-backend"}` if infrastructure is absent or SQLAlchemy reports failure. No exception/connection details are returned. These unversioned infrastructure routes are separate from proposed `/api/v1` domain contracts. Readiness proves connectivity only; schema, permissions and isolation are not assessed. No new domain API is implemented.
