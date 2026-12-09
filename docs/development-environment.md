# Development environment and Phase 01B plan

Assessment date: 2026-12-09, user timezone Asia/Colombo. No dependencies were installed and no Docker resources were changed during Phase 01A.

## Evidence inventory

| Item | Evidence classification | Observation |
|---|---|---|
| Workspace | Verified | `C:\Users\hirun\Desktop\PipeSentinel` |
| Git | Verified | `2.50.1.windows.1`; main branch, no commits and no configured remote at initial inspection |
| Initial contents | Verified | Only `.git` before inspection side effect |
| PowerShell | Verified | 7.6.4 |
| Node.js / npm | Verified | 24.15.0 / 11.12.1 |
| VS Code | Verified | 1.149.0, x64 |
| Windows Python | User-reported | Python 3.13.0; Python works in the user's Windows CMD session |
| Python access here | Verified limitation | `python` and `py` were not resolved on the Codex session PATH; a candidate user installation path could not be inspected due to access denial |
| Docker / Compose | User-reported | Docker 29.7.2, Compose 5.3.1; Docker works in the user's Windows CMD session |
| Docker access here | Verified limitation | `docker` was not resolved on the Codex session PATH; one conventional executable path did not exist |
| WSL2 | User-reported / access limitation | WSL2 setup reported by user; `wsl --status` returned access denied in Codex |
| Docker allocation | User-reported | 12 logical CPUs, approximately 7.61 GiB RAM |

PATH and permission differences between CMD and Codex do not establish missing or broken installations. Do not reinstall or modify Python/Docker to compensate without a verified need and authorization.

The VS Code version probe created an untracked 132-byte `debug.log` containing a crash-handler access-denied message. Its untracked status, size, and exact contents were checked against the earlier observation, and it was removed under the user's explicit authorization. Avoid repeating that probe unnecessarily.

## Runtime decision and dependency gate

Python 3.12 and 3.13 are candidates. Preserve the installed Windows Python 3.13. Select a project runtime separately, likely in Linux containers or an isolated environment. Do not claim full-stack compatibility from an individual package's Python support declaration.

Python's lifecycle table should be rechecked when selecting a runtime: 3.12 is in security-only maintenance with end of life scheduled for October 2028. [Official Python lifecycle](https://devguide.python.org/versions/) (reviewed 2026-12-09).

The currently retrieved Airflow 3.4.0 prerequisites list Python 3.12 and 3.13, describe Windows development through WSL2/Linux containers, and recommend at least 4 GB memory. This is upstream documentation, not a PipeSentinel compatibility test or a selected Airflow version. [Official Airflow prerequisites](https://airflow.apache.org/docs/apache-airflow/stable/installation/prerequisites.html) (reviewed 2026-12-09).

| Group | Phase 01B / later verification concern |
|---|---|
| FastAPI / Pydantic | Compatible major versions and request validation semantics |
| SQLAlchemy / Alembic / PostgreSQL driver | Driver wheels, sync/async approach, migration compatibility |
| NumPy / Pandas / SciPy / scikit-learn / XGBoost | Python support, Linux wheels, mutually compatible constraints |
| Pandera / Pandas | API compatibility, nullable dtypes, schema behavior |
| Airflow / providers | Release-specific constraints, separate environment, optional resource cost |
| MLflow | Tracking/artifact APIs and dependency footprint; isolate demo dependencies |
| LangGraph / Gemini SDK | Defer exact versions to v0.5; validate structured responses, retries, model availability and cost |
| React / TypeScript / build tooling | Node engine support, dependency lockfile, reproducible build |

A future comparison matrix should contain candidate runtime, exact package/image versions, declared Python support, wheel availability, resolver result, smoke-check result, and evidence references. Blank/unrun entries must say unverified. Phase 01B should verify the immediate core first and assess later-library metadata without prematurely installing the entire research stack.

## Proposed Phase 01B sequence — not executed

1. Reconcile tool paths/access with the working CMD session using read-only checks. Do not print environment secrets or dump all environment variables.
2. Inspect exact-version official dependency metadata and compare Python 3.12/3.13. Select a reproducible dependency/lock workflow; pip with a lock generator and uv are alternatives, neither is selected yet.
3. Design minimal core environment isolation and review resource scope, ports, and credentials. Use current patched runtime images when selected; do not assume an old local patch version is appropriate for deployment.
4. Under Phase 01B authorization, resolve/install only in an isolated project environment. Capture solver output and import checks. Do not modify global Python.
5. When separately authorized to run project services, verify database connection, migration and restart behavior using PipeSentinel-only resources. Never start/stop or mutate unrelated containers, images, networks, or volumes.
6. Record evidence, choose runtime, update ADR 0003, and begin the narrow v0.1 implementation only within the next authorized scope.

## Resource and platform strategy

Use a minimal API/worker/PostgreSQL core. API and worker can share an image, not an in-memory work queue. Keep frontend development optional when a minimal API workflow suffices. Airflow and MLflow belong to optional demonstration profiles/environments. With only approximately 7.61 GiB allocated and other workloads present, full-stack feasibility is unverified.

Use unique project-scoped names and volumes; avoid fixed container names and port conflicts. Do not use global prune, broad Compose teardown, or volume deletion commands. No Compose file exists now. `.env.example` is documentation only, with deliberately unusable placeholders and AI disabled.

Windows-mounted bind paths, line endings, executable permissions, and WSL filesystem performance need assessment. Keeping the repository on Windows initially is an assumption, not a performance recommendation. Do not move the repository during this phase.

## Concepts to understand before implementation

- PATH versus installed software; shell permissions versus installation health.
- Virtual environments versus containers; images versus containers versus persistent volumes.
- Runtime versions, package constraints, wheels, lockfiles, and reproducible builds.
- Transactions, unique constraints, migrations, and durable acknowledgment.
- At-least-once processing, idempotency, leases, and retry backoff.
- Event time versus receipt time; freshness schedules and grace periods.
- Baselines, chronological splits, leakage, and held-out evaluation.

Open decisions: dependency manager, exact runtime/packages/PostgreSQL version, local producer authentication, retention limits, port allocation, and available resource headroom. No compatibility or performance results are claimed.
