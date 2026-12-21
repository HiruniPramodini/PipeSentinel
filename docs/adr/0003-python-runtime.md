# ADR 0003: Select a Python runtime after compatibility verification

Status: Python 3.13 project runtime retained by explicit Phase 02 owner requirement. Python 3.13.18 executed current unit/offline checks; optional dependency and platform support matrices remain unverified. See [Phase 02 review](../phase02-review.md).

## Context and concept

The Python interpreter is the runtime executing application/library code. Package compatibility depends on interpreter version, operating system, binary wheels, and the entire dependency graph. Choosing an interpreter from one library's support list is insufficient.

The owner reports Windows Python 3.13.0 working in CMD. Codex could not resolve `python` or `py`; later assessment found the Python directory on PATH but absolute-path inspection denied. This is an execution-access limitation, not proof of a broken installation. Preserve it; do not reinstall Python/Docker or bypass permissions.

## Proposed decision and verification

Phase 01B.1 approval makes Python 3.13 the leading candidate and Python 3.12 the fallback for later owner-led evaluation. uv is preferred and PostgreSQL 18 is a candidate; neither approval proves compatibility. Use isolated environments or Linux images without changing global Python. Prefer a supported patched runtime whose selected dependencies resolve and whose meaningful checks pass. No environment, manifest or lock may be created in the documentation-only phase.

Required evidence: exact candidate versions, supported-Python metadata, available wheels, solver result, import checks, FastAPI validation check, SQLAlchemy/PostgreSQL connection and Alembic migration checks when service execution is authorized. Check future ML library constraints separately. Airflow remains an isolated optional environment; it need not share the backend dependency graph.

The official lifecycle table identifies 3.12's security-only status and October 2028 end of life. This is a maintenance consideration, not a compatibility failure. [Python lifecycle](https://devguide.python.org/versions/) (reviewed 2026-12-09). Recheck lifecycle/support at selection time.

## Industry use and alternatives

Teams standardize runtimes and lock dependencies so development, CI, and deployment behave consistently. Python 3.12 may offer useful existing dependency combinations but has a shorter remaining support window. Python 3.13 may provide more runway but still requires wheel/API checks. Always using the newest release increases migration pressure; always using the oldest supported release can shorten support runway. Conda-managed environments are another option if native dependency needs justify the added toolchain.

## Advantages, limitations, and fit

Evidence-based selection avoids unnecessary host changes and unsupported compatibility claims. Isolation separates application needs from the user's existing projects. It requires deliberate validation and future maintenance; a lockfile cannot prove behavioral correctness.

## Acceptance and revisit conditions

Record the comparison results and rationale before changing this ADR to Accepted. Revisit for security issues, upstream support changes, missing wheels, measured incompatibility, or approaching end of life. Installing or testing candidates is not authorized by this documentation alone.

**Historical Phase 02.11 note:** that documentation checkpoint did not rerun compatibility/integration checks. It is superseded by the executed [Phase 02 report](../phase02-review.md): current local backend and PostgreSQL gates pass; optional combinations/security and production gates remain separate. Stop at owner review before Phase 03.
