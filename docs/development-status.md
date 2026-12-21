# Development status

Phase: **02.11 — SaaS architecture documentation reconciliation**. Reviewed 2026-12-21. Documentation only; no services, tests, migrations, installation, commit or push performed.

## Evidence boundary

| Classification | Evidence and limits |
|---|---|
| Verified observation: implemented files | `backend/src/pipesentinel/api/main.py` defines only `/health`; settings implement validation/caching. Health/config tests, manifest/lock, connectivity diagnostic and scoped PostgreSQL Compose/bootstrap files exist. Static inspection proves file contents, not successful execution. |
| Previously recorded checkpoint claims | [Development environment](development-environment.md) records runtime/package versions, 28 passing tests, lint/type/lock checks and database permission/connectivity results. These were not rerun or independently substantiated during this review. |
| Accepted decisions | Monorepo, modular monolith, batch-first, synchronous SQLAlchemy/Psycopg access, tenant-aware ownership, versioned contracts, durable PostgreSQL work queue and deterministic evidence before optional AI. Acceptance does not imply implementation. |
| Proposals awaiting approval | Organization-based SaaS, shared `app` schema, owner/admin/member organization roles, operator/viewer workspace grants, OIDC identity mapping, scoped producer credentials and transaction-local RLS; see [ADR 0008](adr/0008-organization-saas-model.md). |
| Missing features/evidence | Tenant/domain tables and migrations, SQLAlchemy engine/session lifecycle, identity/authentication/authorization, scoped ingestion, RLS, durable worker, detectors, incidents, SDK, dashboard, AI and CI. No tenant isolation or product release is established. |
| Future features | Rich onboarding, billing, hosted operations, integrations and remediation workflows remain future work subject to release/security gates. |

## Reconciled defaults and contradictions

API settings use loopback port **8100**; the health entrypoint does not consume settings. There is no verified launch configuration/listener. Compose maps default host **55432** to container **5432**. Frontend 5173 and test database 55433 remain proposals. Old API 8000 references are superseded as project defaults.

Phase 01B.1 describes historical documentation work, not current progress. Phase 02.10 database ownership design remains proposed; Phase 02.11 reconciles documentation without accepting or implementing it. The old local management-token approach must be reconciled with OIDC/membership bootstrap before implementation. v0.7 cannot defer foundational authorization or isolation gates for any shared deployment.

## Remaining decisions and owner handoff

Approve the SaaS ADR and role/action matrix; choose OIDC/session and bootstrap flows, credential verifier and revocation semantics, last-owner concurrency, narrow identity/key lookup and worker discovery, RLS/workspace enforcement and sensitive-table grants. Design audit records, maintenance/deletion, retention, quotas and recovery before sharing. Producer source identity and deduplication namespace still need contract alignment.

The template secret, settings-name mismatch and broad default grants are recorded in the [security findings](security-model.md). No secret value is reproduced here. Security configuration remediation remains outstanding.

**LEARN FIRST:** distinguish organization ownership, workspace authorization and database role privileges. Shared schema avoids per-customer provisioning, but a missing scope check can expose another customer's data; RLS adds a database check without replacing application permissions. Separate databases improve operational separation at higher provisioning/migration cost. This proposed model fits the small modular monolith but demands negative integration tests.

**DO IT YOURSELF:** after separate implementation authorization, submit the permission matrix and negative-test plan before implementing the database/security slice. Acceptance: all roles/actions, lifecycle denial, sibling workspaces, cross-organization constraints, credential scope/revocation, owner concurrency and pooled context reuse are covered. Wait for review; this handoff authorizes no implementation.

**INTERVIEW READY:** explain why a valid identity, UUID, non-owner database role or organization-only RLS policy does not prove workspace authorization.
