# ADR 0001: Use a monorepo

Status: Accepted 2026-12-09 by project owner. Decision remains accepted. Phase 02: backend/database foundation locally verified; monitoring/ingestion domain behavior remains future work. See [development status](../development-status.md).

## Context and concept

A monorepo stores related components in one version-controlled repository. PipeSentinel needs coordinated backend, interface, producer contracts, demonstrations, and experiment/evaluation definitions. One contributor needs a clear place to inspect the whole system.

## Decision and operation

Keep the platform, Python SDK, external demonstration, research experiments, evaluation, infrastructure, and documentation in one repository. Maintain separate dependency environments and explicit ownership inside it. A single repository does not mean one dependency set or one runtime process.

The [README target structure](../../README.md#repository-structure) is the intended layout. Phase 01A creates only the approved documentation/configuration files, not empty application directories.

## Industry use and alternatives

Teams use monorepos to review coordinated contract changes and share automation. Multiple repositories allow separate access control, ownership, and releases; a hybrid can isolate a standalone SDK later. Those alternatives add version coordination and cross-repository change overhead now.

## Advantages, limitations, and fit

Atomic changes can update producer contracts and consumers together. Documentation and evaluation remain near implementation. This suits a solo learning project and reduces coordination overhead. Limitations include growing CI scope, accidental dependency coupling, and repository size if generated artifacts are committed. Use scoped checks and exclude generated data/models. Independent package versions remain possible later.

## Revisit conditions

Phase 01B.1 refinement: organization/security/operations documents and future identity/integration modules remain in this repository. Separate backend, demonstration, experiments, SDK and optional AI environments do not require separate repositories or one global dependency graph. Owner-led implementation follows [AGENTS.md](../../AGENTS.md).

Reconsider when separate ownership/security boundaries, independent SDK adoption, or measured repository/CI overhead outweigh coordinated development benefits. Record an ADR before splitting components.
