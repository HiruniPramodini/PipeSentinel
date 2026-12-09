# Development environment and owner-led verification plan

Assessment date: 2026-12-09, user timezone Asia/Colombo. Phase 01A and Phase 01B.1 are documentation work; Phase 01B assessment was read-only. No packages/runtimes were installed or Docker resources modified by these phases. Current authorization excludes setup, manifests/locks, services, global settings and permission bypass.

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

The table above preserves the initial Phase 01A observations, not current Git status. In the subsequent Phase 01B assessment, the working tree was clean on main tracking origin/main, latest commit `b8dd15e`, with remote `https://github.com/HiruniPramodini/PipeSentinel.git`. Commits/remote were created outside the agent's Phase 01A work. Phase 01B.1 began from a clean working tree; documentation changes remain uncommitted.

Further verified Phase 01B observations: Python and Docker directories were present on the Codex PATH, but absolute executable-path inspection returned access denied. Command discovery still failed. Docker info and port inventory could not be obtained. The leading explanation is a session permissions boundary, not simply an omitted PATH entry; the exact underlying mechanism is unverified. Direct shell PyPI access was socket-blocked while browser research worked. `PYTHONPATH` points to unrelated Eclipse SUMO tools; no causal link to the denial was established. Do not dump all environment variables or expose secrets while diagnosing.

Actual container inventory, resource consumption, free headroom and proposed port availability remain unknown. The owner's working CMD session is the appropriate next read-only comparison point. Do not circumvent restrictions or expose a Docker TCP daemon as a workaround.

The VS Code version probe created an untracked 132-byte `debug.log` containing a crash-handler access-denied message. Its untracked status, size, and exact contents were checked against the earlier observation, and it was removed under the user's explicit authorization. Avoid repeating that probe unnecessarily.

## Runtime decision and dependency gate

Python 3.13 is the leading candidate; 3.12 is fallback. uv is the preferred workflow candidate; PostgreSQL 18 is the database candidate. Preserve installed Windows Python 3.13. Select a patched project runtime separately after verification. No exact version is finalized by approval of these candidates. Do not claim compatibility from one package's support declaration.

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

## Proposed owner-led practical sequence — not executed or authorized by this document

1. **LEARN FIRST:** explain PATH/permissions, virtual environments, interpreter versus package version, wheels and locks.
2. **DO IT YOURSELF:** after approval, the owner inventories Python/Docker paths and versions and summarized Docker resources from working CMD, read-only. Acceptance: record commands, shell, safe outputs, unavailable items and a reasoned explanation without reinstalling/changing settings. Submit results and wait.
3. **REVIEW AND VERIFY:** review the inventory; resolve remaining questions without bypassing access restrictions. **GUIDED SUPPORT** supplies progressively stronger hints only as needed.
4. In a separately authorized practical task, the owner prepares a uv/dependency comparison using official exact-version metadata and the matrix in [dependency policy](dependency-policy.md). No manifest or installation happens in Phase 01B.1.
5. After scoped setup approval, the owner creates isolated environments, runs resolution/import/smoke checks, and designs PostgreSQL resources/credentials. Services and migrations require their own authorized scope; preserve all unrelated resources.
6. Record actual results, choose runtime and update ADR 0003 only after evidence. Begin a narrow v0.1 implementation task following the independent-attempt policy, not an automatic full implementation.

## Resource and platform strategy

Use a minimal API/worker/PostgreSQL core with synchronous SQLAlchemy/Psycopg, scoped producer credentials and tenant ownership. API and worker can share an image, not an in-memory durable queue. Keep frontend development optional for the first API slice. Airflow/MLflow belong to optional demonstration environments. With approximately 7.61 GiB allocated and other workloads present, full-stack feasibility is unverified. Proposed port/resource limits are in [operations](operations.md); no availability is claimed.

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

Open decisions: exact uv/runtime/package/image versions, build backend, concrete credential mechanism, retention/audit/backup periods, port availability and resource headroom. uv preference and synchronous access are approved directions, not completed setup. No compatibility or performance results are claimed. **INTERVIEW READY:** explain why a PATH entry plus command-discovery failure does not prove that software is absent.
