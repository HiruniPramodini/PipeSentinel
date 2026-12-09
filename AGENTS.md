# Contributor and coding-agent instructions

## Current phase and authorization

Phase 01A is documentation only. The fourteen foundation files are authorized. Do not implement application code, install dependencies, create empty application directories, start or stop containers, create a remote repository, commit, or push during this phase. Stop after the documentation review. Later work requires the user's next instruction; these restrictions describe this phase rather than a permanent ban on implementation.

Preserve the existing Windows Python 3.13 and Docker installations. Do not modify existing Docker containers, images, networks, or volumes belonging to any project. Future PipeSentinel resource operations must be explicitly scoped and authorized. Never use global Docker cleanup commands.

## Truth and evidence

- Label **verified observations**, **user-reported facts**, **accepted decisions**, **proposals**, **assumptions**, and **future features** distinctly.
- Never represent a planned feature as implemented. Never invent citations, experiment results, compatibility claims, benchmarks, or tests.
- Record source URLs and review dates for external claims. Official documentation describes upstream behavior; it does not prove our integration works.
- Record commands and outcomes accurately, including inaccessible tools. A PATH failure is not proof of a missing installation.
- Keep exact dependency versions provisional until an isolated resolution and smoke-check gate passes.

## Teaching expectations

For important decisions explain: what the concept is, why it is needed, how it works, industry use, alternatives, advantages, limitations, and why it fits PipeSentinel. Use plain English alongside precise technical terms. Explain fundamental ideas before introducing advanced orchestration or algorithms.

## Architecture discipline

- Use the accepted monorepo, modular monolith, and batch-first ADRs as the baseline. Propose consequential changes with an ADR.
- Maintain explicit module ownership and service interfaces. Do not bypass another module's write boundary.
- Keep the core domain-independent. Retail scenarios belong in the demonstration and experiments.
- Treat producer events as untrusted input. Version contracts, validate payloads, and preserve evidence provenance.
- Make processing idempotent and distinguish event time from receipt time. Never promise exactly-once delivery.
- Prefer deterministic checks and interpretable baselines. Include Isolation Forest in experiments; select production methods from measured held-out results.
- Keep AI optional, bounded, read-only, evidence-grounded, and unable to execute remediation autonomously.

## Repository and data hygiene

- Keep credentials, `.env` files, generated data, trained models, local database files, and logs out of Git. `.env.example` must contain placeholders only.
- Version small synthetic scenario definitions, manifests, and safe evaluation summaries rather than large generated artifacts.
- Preserve lockfiles when introduced. Separate backend, Airflow demo, and optional AI dependency environments.
- Do not send raw datasets, secrets, or unrestricted logs to external AI providers. Redaction and explicit configuration are required.
- Do not create a `LICENSE` file until authorized; Apache-2.0 is a preference, not an existing grant.

## Verification and communication

Inspect Git status before changes. Preserve unrelated user changes. Make focused, reversible edits. For documentation, check internal links, required files, status labels, acceptance criteria, and consistency. For later code, run checks appropriate to the changed behavior and report limitations; do not claim unrun checks passed.

Use incremental releases and the gates in `docs/roadmap.md`. Do not weaken evaluation targets merely to claim a release. Explain scope reductions explicitly. End work with changed files, validation evidence, remaining questions, and next steps. Never commit or push without authorization.
