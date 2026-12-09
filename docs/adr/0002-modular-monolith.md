# ADR 0002: Use a modular monolith backend

Status: Accepted 2026-12-09 by project owner. Implementation status: documentation only.

## Context and concept

A modular monolith is one backend codebase and release unit with explicit internal boundaries. PipeSentinel has distinct concerns but does not yet have the team size or measured scaling needs that justify distributed services.

## Decision and operation

Use FastAPI, PostgreSQL, SQLAlchemy, and Alembic with modules for registry/lineage, ingestion, run monitoring, data monitoring, ML monitoring, incidents, diagnosis, and platform services. Exact versions remain unverified. Each domain module owns its writes and exposes services; see [architecture](../system-architecture.md).

API and worker may run as separate processes using the same application image. Persist work in PostgreSQL alongside observations, using transactional enqueue, leases, bounded retry, and idempotent effects. This avoids relying on request-process memory for durable checks. The database queue is accepted initially; exact schema and worker mechanics remain design proposals.

## Industry use and alternatives

Teams use this approach to keep transactions, debugging, and deployments manageable while preserving potential extraction boundaries. Microservices offer independent deployments/scaling but add network failure modes, identity, observability, and distributed consistency work. An unstructured monolith is quicker initially but obscures ownership. A separate broker/task framework offers more mature queuing features but adds operations and dependencies.

## Advantages, limitations, and fit

One backend release simplifies learning, local resource use, and end-to-end changes. PostgreSQL supports durable evidence and a small work queue without an extra service. Limits include shared deployment risk, shared database contention, queue polling overhead, and the need to enforce module discipline. Heavy computation must be outside request handlers; architecture alone does not guarantee reliability.

## Revisit conditions

Consider extracting a module or replacing the queue only after measurements show independent scaling, scheduling, isolation, or ownership needs. Preserve contracts and evaluate migration costs before introducing distributed services.
