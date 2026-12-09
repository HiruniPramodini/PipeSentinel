# Roadmap and release gates

Status: planned, reviewed 2026-12-09. No release is implemented. Estimates assume roughly 8-12 focused hours per week from one undergraduate and will change with learning needs and environment findings. Dates are not promises.

## Foundation and early delivery

Phase 01A creates the fourteen approved foundation files and records decisions. Its exit gate is documentation review, consistent status labels, working internal links, and no implementation or environment mutation. Stop after this phase; do not infer authorization for Phase 01B.

Phase 01B compares Python 3.12/3.13, verifies tool access, reviews dependency metadata, and proposes isolated environment checks. Do not reinstall Python or Docker. Preserve all existing Docker resources. The runtime ADR becomes Accepted only after compatibility evidence and a recorded decision.

**Provisional v0.1 target: approximately one to two weeks from the start of authorized Phase 01B.** This is a stretch target for a narrow working slice, not the entire planned platform. It depends on resolving tool access quickly and avoiding Airflow, ML training, statistical experiments, and broad UI work in v0.1. If access or compatibility blocks progress, revise the estimate transparently.

| Step toward v0.1 | Deliverable | Exit evidence |
|---|---|---|
| Phase 01B | Runtime/dependency comparison and scoped development environment plan | Verified tool paths, candidate matrix, approved isolated validation results |
| Persistence and ingestion | Asset/run identity, migrations, event validation and deduplication | Contract and database integration checks |
| Durable checks | Worker leases/retries, execution and freshness rules | Restart/replay/late-event fixtures |
| Operator slice | Minimal run/incident view and acknowledgment/resolution workflow | A01-A04, A11, A15 demonstrated; focused CI and onboarding instructions |

A synthetic producer script or test fixture can demonstrate v0.1 without Airflow. The future Python SDK should initially wrap only stable ingestion operations. Packaging and rich convenience APIs should not delay the working slice.

## Incremental releases

| Release | Additional work | Gate | Additional effort estimate |
|---|---|---|---|
| v0.1 Pipeline Monitoring | Run events, durable queue, execution/freshness checks, minimal incident workflow | A01-A04, A11, A15 | 1-2 weeks including Phase 01B if feasible |
| v0.2 Data Reliability | Pandas/Pandera adapter, profiles, schema policies, quality checks, data failure fixtures | A05 plus earlier gates | 2-3 weeks |
| v0.3 ML Intelligence | Six anomaly candidates, statistical drift, held-out evaluation, declared lineage correlation | A06-A08 plus earlier gates | 3-4 weeks |
| v0.4 Model Observability | Synthetic forecasting, chronological backtests, delayed actuals, performance alerts, MLflow links | A09-A12 plus earlier gates | 2-3 weeks |
| v0.5 Agentic Investigation | Bounded evidence tools, workflow, optional Gemini, human rubric and failure handling | A13-A15 plus earlier gates | 2-3 weeks |
| v1.0 Professional Public Release | Documentation, operational checks, resource measurements, licensing review, reproducible release evidence | A16 and all cumulative gates | 2-3 weeks |

Acceptance IDs are defined in [product requirements](product-requirements.md). Overall planning range: approximately **12-18 weeks**, plus contingency for access, learning, or evaluation redesign. Small internship-ready releases should be demonstrable before the full project is complete; do not label a prototype production-ready.

## Engineering and research sequencing

1. Persist trustworthy evidence before adding detection sophistication.
2. Build deterministic checks and a small reproducible failure suite.
3. Freeze experimental protocols, compare fixed threshold, Z-score, IQR, MAD, Isolation Forest, and LOF candidate; select using measurements.
4. Add drift and correlation evaluation without assuming either implies causality.
5. Add model outcomes and delayed-label handling before AI explanations.
6. Evaluate AI against a deterministic summary, with provider failure and untrusted-evidence cases.
7. Prepare a public release only after scope, license, setup, limitations, and evidence are reviewable.

Airflow integration is optional demonstration work after the core producer contract works, tentatively v0.2-v0.4 depending on resource measurements. It is not a v0.1 dependency. CI is planned from v0.1; no workflow exists in Phase 01A.

## Risks and scope controls

| Risk | Response |
|---|---|
| Limited Docker memory and other workloads | Measure available capacity; run minimal core; keep Airflow/MLflow optional; never stop unrelated containers |
| Runtime/dependency incompatibility | Separate environments and select supported exact versions from evidence |
| Excessive UI or orchestration scope | Ship one narrow end-to-end operator workflow first |
| Synthetic benchmark overfitting | Hold out scenario families/combinations and publish limitations |
| Poor detector scores | Analyze failure modes and revisit assumptions; do not fabricate or hide results |
| External AI cost/availability | Optional provider, bounded calls, deterministic fallback |
| Undergraduate learning time | Explain decisions and revise estimates without bypassing fundamentals |

## Beyond v1.0

Potential future features include standards adapters, richer connectors, seasonal/multivariate detection, streaming, stronger identity/access controls, and carefully scoped remediation executors. None is committed scope. Each requires a concrete need, design review, resource assessment, and additional acceptance criteria.
