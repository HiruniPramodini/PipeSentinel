# ADR 0006: Start with synchronous SQLAlchemy and Psycopg

Status: Accepted 2026-12-09 for access architecture. Exact versions, connection settings, schemas and implementation remain unverified.

## Context and concept

Synchronous database calls block their executing thread until completion. Async access lets a task yield while waiting but adds lifecycle/concurrency considerations. v0.1 needs understandable transactions and durable queue correctness before high concurrency.

## Decision and operation

Use synchronous SQLAlchemy and Psycopg, one session/transaction context per request or worker unit, explicit commit/rollback and bounded pools/timeouts. Inject sessions into services; do not share sessions concurrently or call blocking operations directly on an async event loop. API/worker may be distinct processes from one image. Alembic controls schema changes through a separate migration role/step.

## Industry use, alternatives and fit

Both synchronous and asynchronous access are used in production. Sync access fits moderate workloads and straightforward debugging; async SQLAlchemy/Psycopg or asyncpg can help I/O concurrency but do not fix slow SQL, missing indexes or saturation. Raw driver SQL is another option for narrow operations; ORM use does not remove the need to understand SQL and transactions.

Advantages are fewer concurrency concepts and a clear owner learning path. Limits include blocked threads, threadpool/connection contention and the need for explicit capacity measurement. CPU-heavy statistics run in workers, not request handlers. No throughput claim is made.

## Verification and revisit

Owner-led tests cover rollback, pooled lifecycle, concurrent idempotency, atomic enqueue, short claims and stale completion against real PostgreSQL. Measure threadpool/pool waits and latency. Revisit if measured I/O concurrency is the bottleneck and async offers a justified benefit; preserve contracts.
