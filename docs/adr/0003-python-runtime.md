# ADR 0003: Select a Python runtime after compatibility verification

Status: Proposed. Reviewed 2026-12-09. No runtime selection, dependency resolution, or compatibility tests have been completed.

## Context and concept

The Python interpreter is the runtime executing application/library code. Package compatibility depends on interpreter version, operating system, binary wheels, and the entire dependency graph. Choosing an interpreter from one library's support list is insufficient.

The owner reports Windows Python 3.13.0 working in CMD. Codex could not resolve `python` or `py`; this is an access/PATH limitation, not proof of a broken installation. Preserve that installation and do not reinstall Python or Docker.

## Proposed decision and verification

Compare Python 3.12 and 3.13 in Phase 01B. Use isolated project environments or Linux images without changing global Python. Prefer a supported patched runtime whose selected dependencies resolve and whose meaningful smoke checks pass. Do not select a runtime merely because it is older or newer.

Required evidence: exact candidate versions, supported-Python metadata, available wheels, solver result, import checks, FastAPI validation check, SQLAlchemy/PostgreSQL connection and Alembic migration checks when service execution is authorized. Check future ML library constraints separately. Airflow remains an isolated optional environment; it need not share the backend dependency graph.

The official lifecycle table identifies 3.12's security-only status and October 2028 end of life. This is a maintenance consideration, not a compatibility failure. [Python lifecycle](https://devguide.python.org/versions/) (reviewed 2026-12-09). Recheck lifecycle/support at selection time.

## Industry use and alternatives

Teams standardize runtimes and lock dependencies so development, CI, and deployment behave consistently. Python 3.12 may offer useful existing dependency combinations but has a shorter remaining support window. Python 3.13 may provide more runway but still requires wheel/API checks. Always using the newest release increases migration pressure; always using the oldest supported release can shorten support runway. Conda-managed environments are another option if native dependency needs justify the added toolchain.

## Advantages, limitations, and fit

Evidence-based selection avoids unnecessary host changes and unsupported compatibility claims. Isolation separates application needs from the user's existing projects. It requires deliberate validation and future maintenance; a lockfile cannot prove behavioral correctness.

## Acceptance and revisit conditions

Record the comparison results and rationale before changing this ADR to Accepted. Revisit for security issues, upstream support changes, missing wheels, measured incompatibility, or approaching end of life. Installing or testing candidates is not authorized by this documentation alone.
