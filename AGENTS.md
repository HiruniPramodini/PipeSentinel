# Contributor and coding-agent instructions

## Current phase and authorization

Current boundary: **Phase 02 owner accepted; Phase 03.01 architecture accepted; Phase 03.02 bearer verification owner accepted with residual token-type/human-subject, JWKS byte/key/global-refresh and deployment-log-redaction gates. Phase 03.03 isolated verification passed: the owner-approved host-port recovery to 15432 preserved the existing image/volume/cluster; reviewed 0002_org_provisioning and exact grants ran only in pipesentinel_test; all 78 PostgreSQL cases and the 353-case full suite passed. Phase 03.03 is formally owner accepted within that reviewed implementation scope on 2026-12-27. Entire Phase 03 and production authentication/authorization readiness are not accepted. Phase 03.04.1/P1–P8 are owner accepted on 2026-12-28. Phase 03.04.2–03.04.7 implementation and isolated verification are explicitly authorized, limited to assessments/trusted context resolution: no writers, directory listing, routes, migrations or new grants. Phase 03.04 assessment implementation and isolated verification are complete: 530 full-suite passes, zero failures/skips; see docs/phase03-04-implementation-review.md. Phase 03.04.1–03.04.7 are formally owner accepted within the assessment-only scope on 2026-12-28. Phase 03.05 implementation remains gated on explicit matrix and required privilege approvals.** Preserve the owner's `.env`; its endpoint edits were owner-performed. No additional identity-provider infrastructure, schema/grant/role/credential changes, Docker operations, commits or pushes without the relevant explicit scope approval. No SQL migration or data mutation targeted the development database. Live cluster role/grant/credential changes require exact scope and owner approval. Apply only reviewed migrations after confirming the isolated target and migration-role access; stop on unsafe/ambiguous targets. Local verification is not production readiness or tenant isolation.

Accepted owner decisions: every human, including owners/admins, requires explicit workspace grants for pipeline/incident access. HTTP lifecycle adapters are deferred to 03.08; successful linking and global status management to separately authorized v0.7 lifecycle work, with proof/authority/audit/owner-continuity gates preserved. The 03.03 acceptance prerequisite is satisfied. The owner has approved the exact matrix and explicitly requested full assisted implementation/testing within the assessment-only scope. Preserve all deferred workflows, re-resolve evidence for each assessment, and never treat ALLOW as durable mutation authority. See docs/phase03-03-acceptance-review.md and docs/phase03-04-organization-action-policy-plan.md.

Preserve the existing Windows Python 3.13 and Docker installations. Do not modify existing Docker containers, images, networks, or volumes belonging to any project. Future PipeSentinel resource operations must be explicitly scoped and authorized. Never use global Docker cleanup commands.

## Truth and evidence

- Label **verified observations**, **user-reported facts**, **accepted decisions**, **proposals**, **assumptions**, and **future features** distinctly.
- Never represent a planned feature as implemented. Never invent citations, experiment results, compatibility claims, benchmarks, or tests.
- Record source URLs and review dates for external claims. Official documentation describes upstream behavior; it does not prove our integration works.
- Record commands and outcomes accurately, including inaccessible tools. A PATH failure is not proof of a missing installation.
- Keep exact dependency versions provisional until an isolated resolution and smoke-check gate passes.

## Teaching expectations

For important decisions explain: what the concept is, why it is needed, how it works, industry use, alternatives, advantages, limitations, and why it fits PipeSentinel. Use plain English alongside precise technical terms. Explain fundamental ideas before introducing advanced orchestration or algorithms.

## Mandatory Developer Ownership and Independent Learning Policy

The user is the primary developer of PipeSentinel and must personally implement and understand its important engineering components. Documentation authorization does not authorize taking over practical implementation.

Whenever a significant practical task arises, explicitly notify the user with **DO IT YOURSELF**. This applies especially to Python environments and dependencies; PostgreSQL setup and schema design; SQL, ORM models, migrations and transactions; backend/REST APIs; external APIs and keys; ETL, preprocessing and feature engineering; statistical calculations; anomaly detection, Isolation Forest and Local Outlier Factor; XGBoost and forecasting; precision, recall, F1 and other metrics; drift and model monitoring; MLflow; Gemini/LangGraph; graph algorithms and incident correlation; authentication, authorization and security; Docker, CI/CD, cloud deployment and observability.

For every important implementation task:

1. Explain concepts, mathematical foundations where relevant, industry use, alternatives, tradeoffs, security and operations.
2. State requirements and expected behavior.
3. Give a practical task with measurable acceptance criteria.
4. Allow an independent attempt; do not implement the task in the meantime.
5. Wait for the user's implementation or explicit request for help.
6. Provide progressively stronger hints when requested: conceptual hint, focused diagnostic guidance, then pseudocode or a small example.
7. Provide a complete implementation only when explicitly requested. A general request to continue a phase is not automatically a request for complete implementations.
8. Review the user's work and guide testing, debugging and integration.

Use these labels consistently:

| Label | Required use |
|---|---|
| **LEARN FIRST** | Concepts, mathematics where relevant, and design explanation before implementation |
| **DO IT YOURSELF** | Independent task, boundaries, deliverables and acceptance criteria; then wait |
| **GUIDED SUPPORT** | Incremental hints and troubleshooting after the user asks for help |
| **CODEX ASSISTED** | Explicitly authorized assistance, including documentation; full implementations still require explicit request |
| **REVIEW AND VERIFY** | Review submitted work, validate behavior, explain errors and remaining evidence |
| **INTERVIEW READY** | Ask the user to explain decisions, alternatives, failure cases and tests in their own words |

Use established, tested libraries where appropriate for production. Keep educational algorithm implementations separate from production code and evaluate them honestly. Never skip the independent attempt to meet a roadmap estimate. Do not perform setup, write implementation files, or run operational changes during a waiting period. Read-only review requested by the user remains permitted within scope.

## Architecture discipline

- Use the accepted monorepo, modular monolith, and batch-first ADRs as the baseline. Propose consequential changes with an ADR.
- Retain accepted tenant-aware architecture, synchronous SQLAlchemy/Psycopg access, versioned REST/telemetry contracts, PostgreSQL durable queue, and deterministic evidence before AI. Exact versions and implementation details remain unverified.
- Derive tenant context from verified credentials; require it in services, persistence, work items, artifacts and evidence access. Never trust a caller's tenant header as authorization. No public development service or shared deployment before its security gates pass.
- Maintain explicit module ownership and service interfaces. Do not bypass another module's write boundary.
- Keep the core domain-independent. Retail scenarios belong in the demonstration and experiments.
- Treat producer events as untrusted input. Version contracts, validate payloads, and preserve evidence provenance.
- Make processing idempotent and distinguish event time from receipt time. Never promise exactly-once delivery.
- Prefer deterministic checks and interpretable baselines. Compare fixed thresholds, Z-score, IQR, MAD, Isolation Forest and Local Outlier Factor; select production methods from measured held-out results. Do not use an LLM for deterministic calculations.
- Keep AI optional, bounded, read-only, evidence-grounded, and unable to execute remediation autonomously.

## Repository and data hygiene

- Keep credentials, `.env` files, generated data, trained models, local database files, and logs out of Git. `.env.example` must contain placeholders only.
- Version small synthetic scenario definitions, manifests, and safe evaluation summaries rather than large generated artifacts.
- Preserve lockfiles when introduced. Separate backend, Airflow demo, and optional AI dependency environments.
- uv is the preferred workflow candidate; Python 3.13 leads, Python 3.12 is fallback, and PostgreSQL 18 is a candidate. Do not mark any runtime/package combination verified before resolution and meaningful execution checks. An optional AI component imported into a worker must be tested in that worker's actual environment.
- Do not send raw datasets, secrets, or unrestricted logs to external AI providers. Redaction and explicit configuration are required.
- Do not create a `LICENSE` file until authorized; Apache-2.0 is a preference, not an existing grant.

## Verification and communication

Inspect Git status before changes. Preserve unrelated user changes. Make focused, reversible edits. For documentation, check internal links, required files, status labels, acceptance criteria, and consistency. For later code, run checks appropriate to the changed behavior and report limitations; do not claim unrun checks passed.

Use incremental releases and the gates in `docs/roadmap.md`. Do not weaken evaluation targets merely to claim a release. Explain scope reductions explicitly. End work with changed files, validation evidence, remaining questions, and next steps. Never commit or push without authorization.
