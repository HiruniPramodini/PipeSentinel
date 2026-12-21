# ADR 0004: Use batch-first monitoring

Status: Accepted 2026-12-09 by project owner. Decision remains accepted. Phase 02: backend/database foundation locally verified; monitoring/ingestion domain behavior remains future work. See [development status](../development-status.md).

## Context and concept

Batch processing evaluates bounded collections or time windows rather than continuously processing every record with low latency. The initial retail forecasting demonstration produces natural batch boundaries and needs reproducible statistical comparisons.

## Decision and operation

Evaluate completed batches, reported profiles, or defined monitoring windows. Accept execution events as they occur; batch-first does not require waiting to record a known failure. Freshness checks use a schedule, timezone, grace period, and last expected successful batch, so a missing completion can still be detected.

Keep event time and receipt time distinct, define late-event reconciliation, and version reference windows. Background work evaluates evidence asynchronously. Batch waiting time must be reported separately from platform processing time.

## Industry use and alternatives

Scheduled ETL and batch scoring systems commonly have explicit data intervals suitable for quality and performance checks. Streaming can reduce latency for continuously arriving events but requires more work on windows, state, late data, backpressure, and recovery. A hybrid may eventually keep batch quality checks while streaming urgent run signals.

## Advantages, limitations, and fit

Bounded inputs simplify replay, debugging, evaluation, and resource planning for one contributor. The approach fits demand forecasting and delayed actuals. Limitations include detection delay while waiting for a batch and sensitivity to window/reference selection. It is not a claim that batch processing is universally better.

## Revisit conditions

Phase 01B.1 refinement: batch-first remains the direction through v1.0. v2.0 streaming/scaling requires new workload/latency evidence. Tenant-scoped observations and immediate failure ingestion remain compatible with batch statistical checks.

Reconsider when a concrete pipeline requires lower latency than batch boundaries can provide and that benefit justifies measured complexity/resource costs. Keep ingestion contracts flexible enough to add event-driven checks without claiming streaming support now.
